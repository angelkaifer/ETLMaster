"""Unir dos tablas, conciliar y generar las combinaciones esperadas."""

import bisect
from collections.abc import Callable
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    es_vacio,
    nombre_visible_tipo,
)

from .nodos_ayudas import (
    _clave_union,
    _clave_union_tipo,
    _columna_existente,
    _con_aviso_cuentas,
    _dinero_texto,
    _es_si,
    _fecha_de_valor,
    _lista_columnas,
    _nombre_libre,
    _numero_o_none,
    _numero_parametro,
    _tipo_efectivo_union,
    particionar,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)

# Modos antiguos de «Unir dos tablas» y su equivalente en palabras.
_MODOS_UNION_ANTIGUOS = {
    "izquierda": "conservar_todas_principal",
    "derecha": "conservar_todas_secundaria",
    "interior": "solo_coinciden",
    "exterior": "conservar_todas_ambas",
    "completa": "conservar_todas_ambas",
}
_MODOS_UNION = (
    "conservar_todas_principal",
    "conservar_todas_secundaria",
    "conservar_todas_ambas",
    "solo_coinciden",
    "solo_sin_coincidencia_principal",
    "solo_sin_coincidencia_secundaria",
)


# Operadores de las condiciones de unión, en palabras en la interfaz.
_OPERADORES_UNION = (
    "igual",
    "distinto",
    "menor",
    "menor_igual",
    "mayor",
    "mayor_igual",
    "contiene",
)
_ETIQUETA_OPERADOR_UNION = {
    "igual": "es igual a",
    "distinto": "es distinto de",
    "menor": "es menor que",
    "menor_igual": "es menor o igual que",
    "mayor": "es mayor que",
    "mayor_igual": "es mayor o igual que",
    "contiene": "contiene",
}
# Tope de parejas que una unión puede crear: cada pareja es una fila.
_MAX_PAREJAS_UNION = 2_000_000
# Sin una igualdad que reparta, comparar cada fila con cada fila se
# para en llano antes de colgar la aplicación.
_MAX_COMPARACIONES_UNION = 20_000_000


def _familia_tipo(tipo: str) -> str:
    """Familia comparable de un tipo de columna."""
    if tipo in ("entero", "numero", "porcentaje"):
        return "numero"
    if tipo in ("fecha", "fecha_hora"):
        return "momento"
    if tipo in ("texto", "email", "url"):
        return "texto"
    return tipo


def _condiciones_union(parametros: dict, principal: Tabla, secundaria: Tabla) -> list[dict]:
    """Condiciones de la unión validadas contra las dos tablas.

    Cada condición es ``{"principal", "operador", "secundaria"}`` con
    las columnas ya resueltas. Sin ``operador`` es «es igual a», como
    las claves de siempre, y también valen los parámetros antiguos
    ``clave_principal``/``clave_secundaria``. Una columna puede salir
    en varias condiciones (precio entre un mínimo y un máximo).

    Raises:
        ValueError: si falta alguna columna, el operador no existe, la
            condición se repite o los tipos no se pueden comparar con
            ese operador, en lenguaje llano.
    """
    crudas = parametros.get("claves")
    lista: list[dict] = []
    if isinstance(crudas, list | tuple) and crudas:
        for cruda in crudas:
            if not isinstance(cruda, dict):
                raise ValueError(
                    "Cada condición debe decir la columna de la tabla "
                    "principal, cómo se compara y la de la secundaria."
                )
            lista.append(
                {
                    "principal": _columna_existente(
                        principal,
                        cruda.get("principal", cruda.get("clave_principal")),
                        "columna principal de la condición",
                    ),
                    "operador": cruda.get("operador") or "igual",
                    "secundaria": _columna_existente(
                        secundaria,
                        cruda.get("secundaria", cruda.get("clave_secundaria")),
                        "columna de la otra tabla de la condición",
                    ),
                }
            )
    elif crudas is not None and not isinstance(crudas, list | tuple):
        raise ValueError("Las condiciones deben ser una lista de comparaciones.")
    else:
        lista.append(
            {
                "principal": _columna_existente(
                    principal, parametros.get("clave_principal"), "clave principal"
                ),
                "operador": "igual",
                "secundaria": _columna_existente(
                    secundaria, parametros.get("clave_secundaria"), "clave de la otra tabla"
                ),
            }
        )
    vistas: set[tuple[str, str, str]] = set()
    for condicion in lista:
        operador = condicion["operador"]
        columna_p: Columna = condicion["principal"]
        columna_s: Columna = condicion["secundaria"]
        if operador not in _OPERADORES_UNION:
            raise ValueError(
                f"Elige cómo comparar «{columna_p.nombre}» con "
                f"«{columna_s.nombre}»: es igual a, es distinto de, es "
                "menor que, es menor o igual que, es mayor que, es "
                "mayor o igual que o contiene."
            )
        triple = (columna_p.nombre, operador, columna_s.nombre)
        if triple in vistas:
            raise ValueError(
                f"La condición «{columna_p.nombre} "
                f"{_ETIQUETA_OPERADOR_UNION[operador]} {columna_s.nombre}» "
                "está repetida: déjala una sola vez."
            )
        vistas.add(triple)
        if operador in ("igual", "distinto"):
            continue
        familia_p = _familia_tipo(columna_p.tipo)
        familia_s = _familia_tipo(columna_s.tipo)
        if operador == "contiene" and (familia_p != "texto" or familia_s != "texto"):
            raise ValueError(
                f"«{columna_p.nombre}» no puede contener a "
                f"«{columna_s.nombre}»: «contiene» solo compara textos y "
                f"«{columna_p.nombre}» es {nombre_visible_tipo(columna_p.tipo)} "
                f"y «{columna_s.nombre}» es {nombre_visible_tipo(columna_s.tipo)}."
            )
        if familia_p != familia_s or familia_p == "si_no":
            raise ValueError(
                f"«{columna_p.nombre}» es {nombre_visible_tipo(columna_p.tipo)} "
                f"y «{columna_s.nombre}» es {nombre_visible_tipo(columna_s.tipo)}: "
                f"no se pueden comparar con «{_ETIQUETA_OPERADOR_UNION[operador]}». "
                "Cambia el tipo de una de las dos columnas para que sean "
                "del mismo tipo."
            )
    return lista


def _valor_comparable_union(valor: Valor, condicion: dict) -> object:
    """Valor listo para comparar en una condición; ``None`` no empareja.

    Vacío nunca empareja, tampoco contra vacío, y un valor que no
    encaja con el tipo de su columna tampoco: esa fila no crea pareja
    por esta condición (si se conserva, la partición la aparta).
    """
    if es_vacio(valor):
        return None
    operador = condicion["operador"]
    if operador in ("igual", "distinto"):
        tipo = _tipo_efectivo_union(condicion["principal"].tipo, condicion["secundaria"].tipo)
        return _clave_union_tipo(valor, tipo)
    familia = _familia_tipo(condicion["principal"].tipo)
    try:
        if familia == "numero":
            return Decimal(str(convertir(valor, "numero")))
        if familia == "momento":
            texto = convertir(valor, "fecha_hora")
            assert isinstance(texto, str)
            momento = datetime.fromisoformat(texto)
            if momento.tzinfo is not None:
                momento = momento.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
            return momento
        if familia == "hora":
            texto = convertir(valor, "hora")
            assert isinstance(texto, str)
            return time.fromisoformat(texto)
        return str(valor).strip().casefold()
    except (ValueError, AssertionError):
        return None


def _cumple_union(operador: str, valor_p: object, valor_s: object) -> bool:
    """Dice si dos valores ya comparables cumplen el operador."""
    if valor_p is None or valor_s is None:
        return False
    if operador == "igual":
        return valor_p == valor_s
    if operador == "distinto":
        return valor_p != valor_s
    if operador == "contiene":
        return str(valor_s) in str(valor_p)
    if operador == "menor":
        return valor_p < valor_s  # type: ignore[operator]
    if operador == "menor_igual":
        return valor_p <= valor_s  # type: ignore[operator]
    if operador == "mayor":
        return valor_p > valor_s  # type: ignore[operator]
    return valor_p >= valor_s  # type: ignore[operator]


def _parejas_union(
    condiciones: list[dict], principal: Tabla, secundaria: Tabla, modo: str
) -> tuple[list[list[int]], set[int], int]:
    """Parejas que cumplen todas las condiciones, sin explotar.

    Las igualdades reparten la secundaria en grupos y solo se comparan
    las filas del mismo grupo; una sola condición de rango se resuelve
    ordenando la secundaria. Sin igualdad que reparta y con demasiadas
    comparaciones, se para en llano antes de colgar. Si las parejas
    pasarían del tope de filas, también se para antes de crearlas.

    Returns:
        Índices de secundaria emparejados por cada fila principal,
        conjunto de índices de secundaria con pareja y total de
        parejas (en «solo sin coincidencia principal» basta saber que
        hay pareja y el total no se usa).
    """
    filas_p = principal.filas
    filas_s = secundaria.filas
    valores_p = [
        [_valor_comparable_union(fila.get(c["principal"].nombre), c) for fila in filas_p]
        for c in condiciones
    ]
    valores_s = [
        [_valor_comparable_union(fila.get(c["secundaria"].nombre), c) for fila in filas_s]
        for c in condiciones
    ]
    iguales = [i for i, c in enumerate(condiciones) if c["operador"] == "igual"]
    candidatos: list[list[int]] | None = None
    if iguales:
        indice: dict[tuple, list[int]] = {}
        for j in range(len(filas_s)):
            clave = tuple(valores_s[i][j] for i in iguales)
            if None not in clave:
                indice.setdefault(clave, []).append(j)
        candidatos = []
        for fila in range(len(filas_p)):
            clave = tuple(valores_p[i][fila] for i in iguales)
            candidatos.append(indice.get(clave, []) if None not in clave else [])
    elif len(condiciones) == 1 and condiciones[0]["operador"] in (
        "menor",
        "menor_igual",
        "mayor",
        "mayor_igual",
    ):
        operador = condiciones[0]["operador"]
        ordenados = sorted(
            (valores_s[0][j], j) for j in range(len(filas_s)) if valores_s[0][j] is not None
        )
        claves_s = [valor for valor, _ in ordenados]
        candidatos = []
        for valor in valores_p[0]:
            if valor is None:
                candidatos.append([])
                continue
            if operador == "menor":
                trozo = ordenados[bisect.bisect_right(claves_s, valor) :]
            elif operador == "menor_igual":
                trozo = ordenados[bisect.bisect_left(claves_s, valor) :]
            elif operador == "mayor":
                trozo = ordenados[: bisect.bisect_left(claves_s, valor)]
            else:
                trozo = ordenados[: bisect.bisect_right(claves_s, valor)]
            candidatos.append(sorted(j for _, j in trozo))
    elif len(filas_p) * len(filas_s) > _MAX_COMPARACIONES_UNION:
        raise ValueError(
            "Esta unión compararía cada fila de una tabla con cada fila "
            f"de la otra ({len(filas_p):,} × {len(filas_s):,} filas) y "
            "tardaría demasiado. Añade una condición de igualdad que "
            "reparta el trabajo (por ejemplo que la zona sea igual) o "
            "filtra antes una de las tablas.".replace(",", ".")
        )
    solo_existir = modo == "solo_sin_coincidencia_principal"
    # Conteo exacto antes de crear parejas cuando los candidatos ya son
    # las parejas (todas las condiciones de igualdad, o una sola de
    # rango resuelta ordenando): una unión explosiva se para contando,
    # sin materializar millones de parejas para descubrirlo (
    # El test de tiempo fallaba bajo carga).
    conteo_exacto = candidatos is not None and (
        len(iguales) == len(condiciones)
        or (
            len(condiciones) == 1
            and condiciones[0]["operador"] in ("menor", "menor_igual", "mayor", "mayor_igual")
        )
    )
    if (
        conteo_exacto
        and not solo_existir
        and modo != "solo_sin_coincidencia_secundaria"
        and candidatos is not None
        and sum(len(candidatas) for candidatas in candidatos) > _MAX_PAREJAS_UNION
    ):
        raise ValueError(
            "Esta unión generaría más de 2.000.000 de filas "
            "porque muchas filas cumplen las condiciones a la "
            "vez y cada pareja crea una fila. Añade una "
            "condición más precisa (por ejemplo que la zona "
            "sea igual) o filtra antes una de las tablas."
        )
    encontradas: list[list[int]] = []
    emparejadas: set[int] = set()
    total_parejas = 0
    for fila in range(len(filas_p)):
        candidatas = candidatos[fila] if candidatos is not None else range(len(filas_s))
        parejas: list[int] = []
        for j in candidatas:
            if all(
                _cumple_union(c["operador"], valores_p[i][fila], valores_s[i][j])
                for i, c in enumerate(condiciones)
            ):
                parejas.append(j)
                emparejadas.add(j)
                total_parejas += 1
                if solo_existir:
                    break
                if (
                    modo != "solo_sin_coincidencia_secundaria"
                    and total_parejas > _MAX_PAREJAS_UNION
                ):
                    raise ValueError(
                        "Esta unión generaría más de 2.000.000 de filas "
                        "porque muchas filas cumplen las condiciones a la "
                        "vez y cada pareja crea una fila. Añade una "
                        "condición más precisa (por ejemplo que la zona "
                        "sea igual) o filtra antes una de las tablas."
                    )
        encontradas.append(parejas)
    return encontradas, emparejadas, total_parejas


def _unir_tablas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Unir dos tablas»: por igualdad de claves o por condiciones.

    Cada condición compara una columna principal con una secundaria
    (igual, distinto, menor/mayor o igual, contiene); deben cumplirse
    todas y cada pareja que cumple crea una fila. De la otra tabla
    solo se añaden las columnas marcadas en
    ``columnas_secundaria_a_anadir``; sin ese parámetro (unión guardada
    antes de poder elegir) se añaden todas como hasta ahora, para no
    romper proyectos existentes. Las columnas de la otra tabla
    comparadas por igualdad no se duplican aunque se marquen: ya están
    representadas por la columna principal de la condición. Una
    marcada con el mismo nombre que una de la principal se añade con
    sufijo («nombre (2)»). Los valores vacíos nunca emparejan.
    """
    principal, secundaria = entradas[0], entradas[1]
    if (
        _es_si(parametros.get("conciliar"), "modo conciliar")
        or parametros.get("modo") == "conciliar"
    ):
        return _conciliar(parametros, principal, secundaria)
    condiciones = _condiciones_union(parametros, principal, secundaria)
    modo_crudo = parametros.get("modo") or "conservar_todas_principal"
    modo = _MODOS_UNION_ANTIGUOS.get(modo_crudo, modo_crudo)
    if modo not in _MODOS_UNION:
        raise ValueError(
            "Elige qué filas se quedan: todas las de la principal, todas "
            "las de la secundaria, todas las de las dos, solo las que "
            "coinciden o solo las que no coinciden en un lado."
        )
    claves_igualdad_s = {c["secundaria"].nombre for c in condiciones if c["operador"] == "igual"}
    elegidas_crudas = parametros.get("columnas_secundaria_a_anadir")
    union_guardada_antigua = elegidas_crudas is None
    if union_guardada_antigua:
        # Compatibilidad: la unión se guardó cuando se añadían todas.
        elegidas = [columna.nombre for columna in secundaria.columnas]
    else:
        elegidas = _lista_columnas(
            secundaria, elegidas_crudas, "columnas de la otra tabla que se añaden"
        )
    elegidas_set = set(elegidas)
    usados = set(principal.nombres())
    traidas: list[tuple[Columna, str]] = []  # (columna secundaria, nombre salida)
    renombradas: list[tuple[str, str]] = []
    for columna in secundaria.columnas:
        if columna.nombre in claves_igualdad_s or columna.nombre not in elegidas_set:
            continue
        nombre_salida = _nombre_libre(columna.nombre, usados)
        usados.add(nombre_salida)
        traidas.append((columna, nombre_salida))
        if nombre_salida != columna.nombre:
            renombradas.append((columna.nombre, nombre_salida))
    columnas = principal.columnas + tuple(
        Columna(nombre_salida, columna.tipo) for columna, nombre_salida in traidas
    )
    encontradas, secundaria_emparejada, total_parejas = _parejas_union(
        condiciones, principal, secundaria, modo
    )
    filas_secundaria = secundaria.filas
    conserva_principal = modo in (
        "conservar_todas_principal",
        "conservar_todas_ambas",
        "solo_sin_coincidencia_principal",
    )
    filas: list[dict] = []
    coincidencias = 0
    for fila, parejas in zip(principal.filas, encontradas, strict=True):
        if parejas:
            coincidencias += 1
            if modo in (
                "solo_sin_coincidencia_principal",
                "solo_sin_coincidencia_secundaria",
            ):
                continue
            for j in parejas:
                otra = filas_secundaria[j]
                nueva = dict(fila)
                for columna, nombre_salida in traidas:
                    nueva[nombre_salida] = otra.get(columna.nombre)
                filas.append(nueva)
        elif conserva_principal:
            nueva = dict(fila)
            for _, nombre_salida in traidas:
                nueva[nombre_salida] = None
            filas.append(nueva)
    if modo in (
        "conservar_todas_secundaria",
        "conservar_todas_ambas",
        "solo_sin_coincidencia_secundaria",
    ):
        for j, otra in enumerate(filas_secundaria):
            if j in secundaria_emparejada:
                continue
            # La fila que solo está en la secundaria enseña su clave de
            # igualdad en la columna principal, para poder reconocerla.
            nueva = {nombre: None for nombre in principal.nombres()}
            for condicion in condiciones:
                if condicion["operador"] == "igual":
                    nueva[condicion["principal"].nombre] = otra.get(condicion["secundaria"].nombre)
            for columna, nombre_salida in traidas:
                nueva[nombre_salida] = otra.get(columna.nombre)
            filas.append(nueva)
    avisos: list[str] = []
    con_condiciones = any(c["operador"] != "igual" for c in condiciones)
    if coincidencias == 0 and principal.filas and modo != "solo_sin_coincidencia_principal":
        primera = condiciones[0]
        avisos.append(
            f"No hemos encontrado coincidencias entre «{primera['principal'].nombre}» y "
            f"«{primera['secundaria'].nombre}» que cumplan las condiciones. "
            "Revisa los valores de las dos tablas (espacios al final o "
            "ceros delante hacen que no coincidan)."
        )
    elif con_condiciones and modo != "solo_sin_coincidencia_principal":
        sin_principal = len(principal.filas) - coincidencias
        sin_secundaria = len(filas_secundaria) - len(secundaria_emparejada)
        avisos.append(
            f"{total_parejas} {'pareja cumple' if total_parejas == 1 else 'parejas cumplen'} "
            f"las condiciones; {sin_principal} "
            f"{'fila' if sin_principal == 1 else 'filas'} de la principal y "
            f"{sin_secundaria} {'fila' if sin_secundaria == 1 else 'filas'} "
            "de la otra tabla quedan sin pareja."
        )
    resultado = particionar(Tabla(columnas, filas), avisos=tuple(avisos))
    no_elegidas = [
        columna.nombre
        for columna in secundaria.columnas
        if columna.nombre not in elegidas_set and columna.nombre not in claves_igualdad_s
    ]
    palabra_anadidas = "añadida" if len(traidas) == 1 else "añadidas"
    palabra_elegidas = "elegida" if len(no_elegidas) == 1 else "elegidas"
    palabra_comparadas = "comparada" if len(claves_igualdad_s) == 1 else "comparadas"
    frase_no_duplica = (
        "que no se duplica porque ya está representada"
        if len(claves_igualdad_s) == 1
        else "que no se duplican porque ya están representadas"
    )
    cuentas = (
        f"Columnas: {len(principal.columnas)} de la principal + "
        f"{len(traidas)} {palabra_anadidas} de la otra tabla = {len(columnas)}. "
        f"De las {len(secundaria.columnas)} columnas de la otra tabla: "
        f"{len(traidas)} {palabra_anadidas}, {len(no_elegidas)} no "
        f"{palabra_elegidas} y {len(claves_igualdad_s)} "
        f"{palabra_comparadas} por igualdad, {frase_no_duplica} "
        "por la columna de la "
        "principal con la que se comparan. "
        f"Filas: {len(principal.filas)} en la principal y "
        f"{len(filas_secundaria)} en la otra tabla; "
        + (
            f"{coincidencias} de la principal "
            f"{'tiene' if coincidencias == 1 else 'tienen'} pareja; salen "
            if modo == "solo_sin_coincidencia_principal"
            else f"{total_parejas} {'pareja' if total_parejas == 1 else 'parejas'}; salen "
        )
        + f"{len(filas)} {'fila' if len(filas) == 1 else 'filas'} en total "
        f"({len(resultado.tabla.filas)} en la salida correcta y "
        f"{len(resultado.filas_error)} apartadas en la de error)."
    )
    if no_elegidas:
        lista = ", ".join(f"«{nombre}»" for nombre in no_elegidas)
        cuentas += f" No se añaden por no estar elegidas: {lista}."
    if renombradas:
        lista = ", ".join(f"«{antes}» sale como «{despues}»" for antes, despues in renombradas)
        cuentas += f" Mismo nombre que en la principal, con sufijo para no pisarla: {lista}."
    if union_guardada_antigua:
        cuentas += (
            " Esta unión se guardó antes de poder elegir columnas, así "
            "que se añaden todas como hasta ahora; edita el paso y "
            "desmarca las que no quieras."
        )
    return _con_aviso_cuentas(resultado, cuentas)


def _filas_sin_pareja(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Filas sin pareja en la otra tabla»: el anti-join en llano.

    Se queda con las filas de un lado que no cumplen las condiciones
    con ninguna fila del otro, con solo las columnas de ese lado. Es
    el «lo esperado que falta» sin montar Buscar + Filtrar vacío.
    Una clave vacía nunca empareja: esas filas salen como sin pareja
    y el aviso las cuenta aparte para que se revisen.
    """
    principal, secundaria = entradas[0], entradas[1]
    lado = parametros.get("lado") or "principal"
    if lado not in ("principal", "secundaria"):
        raise ValueError(
            "Elige qué filas quieres ver: las de la principal sin "
            "pareja en la otra tabla, o las de la otra tabla sin "
            "pareja en la principal."
        )
    condiciones = _condiciones_union(parametros, principal, secundaria)
    modo = (
        "solo_sin_coincidencia_principal"
        if lado == "principal"
        else "solo_sin_coincidencia_secundaria"
    )
    encontradas, secundaria_emparejada, _ = _parejas_union(condiciones, principal, secundaria, modo)
    if lado == "principal":
        tabla_lado, filas_lado = principal, principal.filas
        sin_pareja = [
            fila for fila, parejas in zip(filas_lado, encontradas, strict=True) if not parejas
        ]
        con_pareja = len(filas_lado) - len(sin_pareja)
        nombre_lado, nombre_otro = "la principal", "la otra tabla"
        columnas_clave = [c["principal"].nombre for c in condiciones]
    else:
        tabla_lado, filas_lado = secundaria, secundaria.filas
        sin_pareja = [fila for j, fila in enumerate(filas_lado) if j not in secundaria_emparejada]
        con_pareja = len(filas_lado) - len(sin_pareja)
        nombre_lado, nombre_otro = "la otra tabla", "la principal"
        columnas_clave = [c["secundaria"].nombre for c in condiciones]
    avisos = [
        f"{len(sin_pareja)} de {len(filas_lado)} "
        f"{'fila' if len(filas_lado) == 1 else 'filas'} de {nombre_lado} "
        f"no {'tiene' if len(sin_pareja) == 1 else 'tienen'} pareja en "
        f"{nombre_otro}; {con_pareja} sí "
        f"{'tiene' if con_pareja == 1 else 'tienen'}."
    ]
    con_clave_vacia = sum(
        1 for fila in sin_pareja if any(es_vacio(fila.get(nombre)) for nombre in columnas_clave)
    )
    if con_clave_vacia:
        avisos.append(
            f"{con_clave_vacia} de las que salen "
            f"{'tiene' if con_clave_vacia == 1 else 'tienen'} la clave "
            "vacía: sin clave no pueden tener pareja, revísalas antes "
            "de darlas por faltantes."
        )
    return particionar(
        Tabla(tabla_lado.columnas, [dict(fila) for fila in sin_pareja]),
        avisos=tuple(avisos),
    )


# Tope de combinaciones esperadas: cada combinación es una fila.
_MAX_COMBINACIONES_ESPERADAS = 2_000_000


def _combinaciones_distintas(tabla: Tabla, nombres: list[str]) -> tuple[list[dict], int]:
    """Combinaciones distintas de unas columnas, en orden de llegada.

    Las filas con alguna de esas columnas vacía no generan
    combinación: se cuentan aparte para avisar en llano.
    """
    vistas: set[tuple] = set()
    combinaciones: list[dict] = []
    con_vacio = 0
    for fila in tabla.filas:
        if any(es_vacio(fila.get(nombre)) for nombre in nombres):
            con_vacio += 1
            continue
        clave = tuple(_clave_union(fila.get(nombre)) for nombre in nombres)
        if clave in vistas:
            continue
        vistas.add(clave)
        combinaciones.append({nombre: fila.get(nombre) for nombre in nombres})
    return combinaciones, con_vacio


def _generar_esperadas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Generar combinaciones esperadas»: cada valor con cada valor.

    Combina las combinaciones distintas de las columnas elegidas en
    la primera tabla con las de la segunda (cliente × mes). Cruzado
    después con «Filas sin pareja en la otra tabla» dice lo esperado
    que falta. Sin columnas elegidas en un lado, error en llano.
    """
    principal, secundaria = entradas[0], entradas[1]
    nombres_p = _lista_columnas(
        principal, parametros.get("columnas_principal"), "columnas de la primera tabla"
    )
    nombres_s = _lista_columnas(
        secundaria, parametros.get("columnas_secundaria"), "columnas de la segunda tabla"
    )
    if not nombres_p:
        raise ValueError("Elige al menos una columna de la primera tabla, por ejemplo el cliente.")
    if not nombres_s:
        raise ValueError("Elige al menos una columna de la segunda tabla, por ejemplo el mes.")
    combinaciones_p, vacias_p = _combinaciones_distintas(principal, nombres_p)
    combinaciones_s, vacias_s = _combinaciones_distintas(secundaria, nombres_s)
    total = len(combinaciones_p) * len(combinaciones_s)
    if total > _MAX_COMBINACIONES_ESPERADAS:
        raise ValueError(
            f"Eso generaría {total:,}".replace(",", ".")
            + " combinaciones esperadas y es demasiado. Elige columnas "
            "con menos valores distintos o filtra antes una de las "
            "tablas."
        )
    usados = set(nombres_p)
    columnas = [principal.columna(nombre) for nombre in nombres_p]
    nombres_salida_s: list[tuple[str, str]] = []
    for nombre in nombres_s:
        nombre_salida = _nombre_libre(nombre, usados)
        usados.add(nombre_salida)
        nombres_salida_s.append((nombre, nombre_salida))
        columna = secundaria.columna(nombre)
        assert columna is not None
        columnas.append(Columna(nombre_salida, columna.tipo))
    filas = [
        {**combinacion_p, **{salida: combinacion_s[nombre] for nombre, salida in nombres_salida_s}}
        for combinacion_p in combinaciones_p
        for combinacion_s in combinaciones_s
    ]
    avisos = [
        f"Se han generado {total} "
        f"{'combinación esperada' if total == 1 else 'combinaciones esperadas'} "
        f"({len(combinaciones_p)} × {len(combinaciones_s)}). Crúzalas "
        "con lo que ha llegado usando «Filas sin pareja en la otra "
        "tabla» para ver las que faltan."
    ]
    for vacias, nombre_tabla in ((vacias_p, "la primera"), (vacias_s, "la segunda")):
        if vacias:
            avisos.append(
                f"{vacias} {'fila' if vacias == 1 else 'filas'} de "
                f"{nombre_tabla} tabla "
                f"{'tiene' if vacias == 1 else 'tienen'} la columna "
                "elegida vacía y no "
                f"{'genera' if vacias == 1 else 'generan'} combinación."
            )
    return particionar(
        Tabla(tuple(c for c in columnas if c is not None), filas),
        avisos=tuple(avisos),
    )


def _conciliar_con_reparto(
    *,
    principales: list,
    secundarias: list,
    errores: list,
    principal: Tabla,
    traidas: list,
    columnas_base: tuple,
    nombre_esta_en: str,
    etiquetas: dict,
    grupo_principal: str | None,
    grupo_secundaria: str | None,
    con_fecha: bool,
    tolerancia_dias: Decimal,
    tolerancia_centimos: Decimal,
    clave_grupo: Callable,
    importe_comparable: Callable,
    aviso_signo: str,
) -> ResultadoAccion:
    """Conciliar repartiendo: cobro agrupado y pago parcial.

    Primero cuadran las parejas exactas uno a uno (como sin reparto) y
    después el resto se reparte dentro del mismo grupo y signo, por
    orden de fecha y de llegada, hasta agotar cobro o factura. Sale
    una fila por asignación, con «estado del cobro», «importe
    asignado» (suma el total asignado) e «importe pendiente» (en la
    última asignación de cada factura, para no contarlo dos veces).
    Lo que sobra de un cobro sale en su fila de secundaria. La suma
    asignada es el menor de los totales compatibles, al céntimo salvo
    la tolerancia de céntimos, que se perdona y se dice en el aviso.
    Si en algún reparto había varias candidatas igual de válidas, el
    aviso lo dice: no se inventa la asignación en silencio.
    """
    tolerancia = tolerancia_centimos / Decimal(100)
    usados = {columna.nombre for columna in columnas_base}
    nombre_estado = _nombre_libre("estado del cobro", usados)
    usados.add(nombre_estado)
    nombre_asignado = _nombre_libre("importe asignado", usados)
    usados.add(nombre_asignado)
    nombre_pendiente = _nombre_libre("importe pendiente", usados)
    columnas = columnas_base + (
        Columna(nombre_estado, "texto"),
        Columna(nombre_asignado, "numero"),
        Columna(nombre_pendiente, "numero"),
    )

    necesarios: list[Decimal | None] = []
    for fila, cantidad, _dia in principales:
        comparable = importe_comparable(fila, cantidad)
        necesarios.append(-comparable if comparable is not None else None)
    resto_principal = [
        abs(necesario) if necesario is not None else Decimal(0) for necesario in necesarios
    ]
    resto_secundaria = [
        abs(cantidad) if cantidad is not None else Decimal(0)
        for _fila, cantidad, _dia in secundarias
    ]
    asignaciones: list[list[tuple[int, Decimal]]] = [[] for _ in principales]
    veces_secundaria = [0] * len(secundarias)
    ambigua = False

    def signo(valor: Decimal) -> int:
        return (valor > 0) - (valor < 0)

    def compatible(i: int, j: int) -> bool:
        necesario = necesarios[i]
        cantidad_secundaria = secundarias[j][1]
        if necesario is None or cantidad_secundaria is None:
            return False
        if clave_grupo(principales[i][0], grupo_principal) is None:
            return False
        if clave_grupo(principales[i][0], grupo_principal) != clave_grupo(
            secundarias[j][0], grupo_secundaria
        ):
            return False
        if signo(necesario) != signo(cantidad_secundaria):
            return False
        if con_fecha:
            dia, otro_dia = principales[i][2], secundarias[j][2]
            if dia is None or otro_dia is None:
                return False
            if abs((dia - otro_dia).days) > tolerancia_dias:
                return False
        return True

    def asignar(i: int, j: int, cantidad: Decimal) -> None:
        asignaciones[i].append((j, cantidad))
        veces_secundaria[j] += 1
        resto_principal[i] -= cantidad
        resto_secundaria[j] -= cantidad
        if resto_principal[i] <= tolerancia:
            resto_principal[i] = Decimal(0)
        if resto_secundaria[j] <= tolerancia:
            resto_secundaria[j] = Decimal(0)

    # 1) Parejas exactas primero, como en el uno a uno de siempre.
    for i in range(len(principales)):
        if necesarios[i] is None or resto_principal[i] == 0 and necesarios[i] != 0:
            continue
        candidatas = []
        for j in range(len(secundarias)):
            if veces_secundaria[j] or not compatible(i, j):
                continue
            diferencia = abs(necesarios[i] - secundarias[j][1])  # type: ignore[operator]
            if diferencia <= tolerancia:
                dias = 0
                if con_fecha:
                    dias = abs((principales[i][2] - secundarias[j][2]).days)
                candidatas.append((diferencia, dias, j))
        if not candidatas:
            continue
        candidatas.sort()
        if len(candidatas) > 1 and candidatas[0][:2] == candidatas[1][:2]:
            ambigua = True
        j = candidatas[0][2]
        asignar(i, j, resto_principal[i])
        resto_secundaria[j] = Decimal(0)

    # 2) Reparto del resto por fecha (las sin fecha, al final) y, a
    # igual fecha, por orden de llegada; cobros igual. Así el cobro
    # agrupado paga primero las facturas más antiguas.
    orden_principal = sorted(
        range(len(principales)),
        key=lambda i: (
            principales[i][2] is None,
            principales[i][2] or date.min,
            i,
        ),
    )
    orden_secundaria = sorted(
        range(len(secundarias)),
        key=lambda j: (secundarias[j][2] is None, secundarias[j][2] or date.min, j),
    )
    for i in orden_principal:
        while resto_principal[i] > 0:
            candidatas = [
                j for j in orden_secundaria if resto_secundaria[j] > 0 and compatible(i, j)
            ]
            if not candidatas:
                break
            if len(candidatas) > 1:
                fechas = [secundarias[j][2] for j in candidatas[:2]]
                if not con_fecha or fechas[0] == fechas[1]:
                    ambigua = True
            j = candidatas[0]
            asignar(i, j, min(resto_principal[i], resto_secundaria[j]))

    filas: list[dict] = []
    pagadas = en_parte = sin_pagar = 0
    total_asignado = Decimal(0)
    for i, (fila, _cantidad, _dia) in enumerate(principales):
        asignado_total = sum((cantidad for _j, cantidad in asignaciones[i]), Decimal(0))
        total_asignado += asignado_total
        pendiente = resto_principal[i]
        if necesarios[i] is None:
            estado = "sin importe"
        elif pendiente == 0:
            estado = "pagada del todo"
            pagadas += 1
        elif asignado_total > 0:
            estado = f"pagada en parte: faltan {_dinero_texto(pendiente)}"
            en_parte += 1
        else:
            estado = "sin pagar"
            sin_pagar += 1
        if not asignaciones[i]:
            nueva = dict(fila)
            for _columna, nombre_salida in traidas:
                nueva[nombre_salida] = None
            nueva[nombre_esta_en] = etiquetas["etiqueta_principal"]
            nueva[nombre_estado] = estado
            nueva[nombre_asignado] = 0.0
            nueva[nombre_pendiente] = float(pendiente) if necesarios[i] is not None else None
            filas.append(nueva)
            continue
        for posicion, (j, cantidad) in enumerate(asignaciones[i]):
            nueva = dict(fila)
            otra = secundarias[j][0]
            for columna, nombre_salida in traidas:
                nueva[nombre_salida] = otra.get(columna.nombre)
            nueva[nombre_esta_en] = etiquetas["etiqueta_ambas"]
            texto_estado = estado
            if veces_secundaria[j] > 1:
                texto_estado += f"; el cobro se reparte entre {veces_secundaria[j]} facturas"
            nueva[nombre_estado] = texto_estado
            nueva[nombre_asignado] = float(cantidad)
            # El pendiente va solo en la última asignación: sumarlo en
            # todas las filas lo contaría varias veces.
            nueva[nombre_pendiente] = (
                float(pendiente) if posicion == len(asignaciones[i]) - 1 else None
            )
            filas.append(nueva)
    sobra_total = Decimal(0)
    cobros_repartidos = sum(1 for veces in veces_secundaria if veces > 1)
    for j, (otra, cantidad, _dia) in enumerate(secundarias):
        sobra = resto_secundaria[j]
        if veces_secundaria[j] and sobra == 0:
            continue
        sobra_total += sobra
        nueva = {nombre: None for nombre in principal.nombres()}
        if grupo_principal is not None and grupo_secundaria is not None:
            nueva[grupo_principal] = otra.get(grupo_secundaria)
        for columna, nombre_salida in traidas:
            nueva[nombre_salida] = otra.get(columna.nombre)
        nueva[nombre_esta_en] = etiquetas["etiqueta_secundaria"]
        if cantidad is None:
            nueva[nombre_estado] = "sin importe"
        elif veces_secundaria[j]:
            nueva[nombre_estado] = f"sobran {_dinero_texto(sobra)} sin asignar"
        else:
            nueva[nombre_estado] = "sin asignar"
        nueva[nombre_asignado] = 0.0
        nueva[nombre_pendiente] = float(sobra) if cantidad is not None else None
        filas.append(nueva)
    aviso = (
        f"Reparto hecho: asignados {_dinero_texto(total_asignado)} en "
        f"{sum(len(a) for a in asignaciones)} asignaciones; {pagadas} "
        f"pagadas del todo, {en_parte} en parte y {sin_pagar} sin pagar; "
        f"{cobros_repartidos} cobros repartidos entre varias facturas; "
        f"sobran {_dinero_texto(sobra_total)} sin asignar. Primero han "
        "cuadrado las parejas exactas y después se ha repartido por "
        "orden de fecha dentro de cada grupo."
    )
    if tolerancia > 0:
        aviso += (
            f" Las diferencias de hasta {_dinero_texto(tolerancia)} se "
            "han dado por pagadas (tolerancia de céntimos)."
        )
    if ambigua:
        aviso += (
            " Ojo: había varias formas de repartir igual de válidas y se "
            "ha seguido el orden de fecha y de llegada; revísalo antes "
            "de darlo por bueno."
        )
    if grupo_principal is not None:
        aviso += (
            f" Cada valor de «{grupo_principal}» se ha repartido por "
            "separado: ningún importe se ha cruzado entre grupos."
        )
    aviso += aviso_signo
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=(aviso,))


def _conciliar(parametros: dict, principal: Tabla, secundaria: Tabla) -> ResultadoAccion:
    """Modo conciliar de «Unir dos tablas»: uno a uno por importe.

    Empareja cada fila principal con como mucho una secundaria cuyo
    importe sea el mismo (dentro de la tolerancia de céntimos) y cuya
    fecha diste como mucho la tolerancia de días, si se dan las
    columnas de fecha. El signo se compara según ``signo_importes``:
    ``contrario`` (defecto, banco contra contabilidad), ``mismo`` (un
    cobro positivo en las dos tablas) o ``segun_valor`` (las filas de
    la principal cuyo valor en ``columna_signo_principal`` está en
    ``valor_signo_cambiado`` se comparan con el signo cambiado; así
    emitidas y recibidas con el total siempre positivo cuadran contra
    el banco sin columnas técnicas de signo). Añade la columna «está
    en» con la etiqueta de cada lado o la de las dos. Un cobro que
    paga varias facturas no se empareja: queda sin pareja en su lado.
    Con columna de grupo, cada valor se concilia por separado (un
    importe de un cliente nunca se cruza con otro) y el grupo vacío no
    empareja con nada, como las claves vacías de la unión.
    """
    importe_principal = _columna_existente(
        principal, parametros.get("columna_importe_principal"), "columna de importe principal"
    ).nombre
    importe_secundaria = _columna_existente(
        secundaria, parametros.get("columna_importe_secundaria"), "columna de importe secundaria"
    ).nombre
    fecha_principal_cruda = parametros.get("columna_fecha_principal")
    fecha_secundaria_cruda = parametros.get("columna_fecha_secundaria")
    if bool(fecha_principal_cruda) != bool(fecha_secundaria_cruda):
        raise ValueError(
            "Para conciliar por fecha elige la columna de fecha en las dos tablas, o en ninguna."
        )
    grupo_principal_crudo = parametros.get("columna_grupo_principal")
    grupo_secundaria_crudo = parametros.get("columna_grupo_secundaria")
    if bool(grupo_principal_crudo) != bool(grupo_secundaria_crudo):
        raise ValueError(
            "Para conciliar por grupo elige la columna de grupo en las dos "
            "tablas (por ejemplo el cliente en las dos), o en ninguna."
        )
    grupo_principal = (
        _columna_existente(principal, grupo_principal_crudo, "columna de grupo principal").nombre
        if grupo_principal_crudo
        else None
    )
    grupo_secundaria = (
        _columna_existente(
            secundaria, grupo_secundaria_crudo, "columna de grupo de la otra tabla"
        ).nombre
        if grupo_secundaria_crudo
        else None
    )
    fecha_principal = (
        _columna_existente(principal, fecha_principal_cruda, "columna de fecha principal").nombre
        if fecha_principal_cruda
        else None
    )
    fecha_secundaria = (
        _columna_existente(secundaria, fecha_secundaria_cruda, "columna de fecha secundaria").nombre
        if fecha_secundaria_cruda
        else None
    )
    signo_importes = parametros.get("signo_importes") or "contrario"
    if signo_importes not in ("contrario", "mismo", "segun_valor"):
        raise ValueError(
            "Elige cómo vienen los importes: con el signo contrario, "
            "con el mismo signo o según un valor de la principal."
        )
    columna_signo = None
    valores_signo_cambiado: set[str] = set()
    if signo_importes == "segun_valor":
        if not parametros.get("columna_signo_principal"):
            raise ValueError(
                "Para conciliar según un valor elige la columna que "
                "dice el tipo en la principal (por ejemplo «tipo»)."
            )
        columna_signo = _columna_existente(
            principal, parametros.get("columna_signo_principal"), "columna del tipo"
        ).nombre
        crudo_valores = parametros.get("valor_signo_cambiado")
        if isinstance(crudo_valores, str):
            valores_signo_cambiado = {
                parte.strip().casefold()
                for parte in crudo_valores.replace(";", ",").split(",")
                if parte.strip()
            }
        if not valores_signo_cambiado:
            raise ValueError(
                "Di qué valor va con el signo cambiado (por ejemplo "
                "«emitida»), o elige otra forma de comparar el signo."
            )
    tolerancia_dias = _numero_parametro(parametros, "tolerancia_dias", 0)
    tolerancia_centimos = _numero_parametro(parametros, "tolerancia_centimos", 0)
    if tolerancia_dias < 0 or tolerancia_centimos < 0:
        raise ValueError("Las tolerancias de conciliar no pueden ser negativas.")
    etiquetas = {}
    for clave, por_defecto in (
        ("etiqueta_principal", "principal"),
        ("etiqueta_secundaria", "secundaria"),
        ("etiqueta_ambas", "las dos"),
    ):
        cruda = parametros.get(clave)
        etiquetas[clave] = (
            cruda.strip() if isinstance(cruda, str) and cruda.strip() else por_defecto
        )
    nombre_esta_en_crudo = parametros.get("columna_esta_en") or "está en"
    if not isinstance(nombre_esta_en_crudo, str) or not nombre_esta_en_crudo.strip():
        raise ValueError("Pon un nombre a la columna «está en».")
    nombre_esta_en = nombre_esta_en_crudo.strip()
    usados = set(principal.nombres()) | {nombre_esta_en}
    if nombre_esta_en in principal.nombres():
        raise ValueError(
            f"Ya hay una columna llamada «{nombre_esta_en}». Elige otro nombre "
            "para la columna «está en»."
        )
    traidas: list[tuple[Columna, str]] = []
    for columna in secundaria.columnas:
        nombre_salida = _nombre_libre(columna.nombre, usados)
        usados.add(nombre_salida)
        traidas.append((columna, nombre_salida))
    columnas = (
        principal.columnas
        + tuple(Columna(nombre_salida, columna.tipo) for columna, nombre_salida in traidas)
        + (Columna(nombre_esta_en, "texto"),)
    )

    def datos(fila: dict, importe: str, fecha: str | None) -> tuple[Decimal | None, date | None]:
        cantidad = _numero_o_none(fila.get(importe), importe)
        dia = None
        if fecha is not None and not es_vacio(fila.get(fecha)):
            try:
                dia = _fecha_de_valor(fila.get(fecha))
            except ValueError as exc:
                raise ValueError(f"«{fecha}» vale «{fila.get(fecha)}» y no es una fecha.") from exc
        return cantidad, dia

    # Las filas con importe o fecha que no valen van a error con su
    # motivo; las de importe vacío no emparejan (vacío no es 0) y quedan
    # en su lado.
    errores: list[FilaError] = []
    principales: list[tuple[dict, Decimal | None, date | None]] = []
    for fila in principal.filas:
        try:
            cantidad, dia = datos(fila, importe_principal, fecha_principal)
        except ValueError as exc:
            errores.append(FilaError(fila, (importe_principal,), str(exc)))
        else:
            principales.append((fila, cantidad, dia))
    secundarias: list[tuple[dict, Decimal | None, date | None]] = []
    for fila in secundaria.filas:
        try:
            cantidad, dia = datos(fila, importe_secundaria, fecha_secundaria)
        except ValueError as exc:
            errores.append(FilaError(fila, (importe_secundaria,), str(exc)))
        else:
            secundarias.append((fila, cantidad, dia))

    # Con grupo, las secundarias libres se reparten por valor de grupo:
    # una principal solo mira las de su mismo grupo. Sin grupo, un solo
    # saco (clave None) y el comportamiento es el de siempre.
    def clave_grupo(fila: dict, columna: str | None) -> tuple | None:
        if columna is None:
            return ("todas",)
        return _clave_union(fila.get(columna))

    libres_por_grupo: dict[tuple, set[int]] = {}
    for indice, (fila_secundaria, _, _) in enumerate(secundarias):
        clave = clave_grupo(fila_secundaria, grupo_secundaria)
        if clave is not None:
            libres_por_grupo.setdefault(clave, set()).add(indice)
    libres = set(range(len(secundarias)))

    def importe_comparable(fila: dict, cantidad: Decimal | None) -> Decimal | None:
        """Importe principal listo para sumar contra la secundaria.

        Con signo contrario se suma tal cual (500 + -500 = 0); con el
        mismo signo se cambia antes (-500 + 500 = 0); según valor, solo
        se cambia en las filas del valor indicado («emitida»).
        """
        if cantidad is None:
            return None
        if signo_importes == "mismo":
            return -cantidad
        if signo_importes == "segun_valor" and columna_signo is not None:
            valor = fila.get(columna_signo)
            if isinstance(valor, str) and valor.strip().casefold() in valores_signo_cambiado:
                return -cantidad
        return cantidad

    if _es_si(parametros.get("reparto"), "reparto en conciliar"):
        aviso_signo = ""
        if signo_importes == "mismo":
            aviso_signo = " Importes comparados con el mismo signo en las dos tablas."
        elif signo_importes == "segun_valor":
            aviso_signo = (
                f" Importes comparados según «{columna_signo}»: "
                f"«{'», «'.join(sorted(valores_signo_cambiado))}» con el "
                "signo cambiado."
            )
        return _conciliar_con_reparto(
            principales=principales,
            secundarias=secundarias,
            errores=errores,
            principal=principal,
            traidas=traidas,
            columnas_base=columnas,
            nombre_esta_en=nombre_esta_en,
            etiquetas=etiquetas,
            grupo_principal=grupo_principal,
            grupo_secundaria=grupo_secundaria,
            con_fecha=fecha_principal is not None,
            tolerancia_dias=Decimal(str(tolerancia_dias)),
            tolerancia_centimos=Decimal(str(tolerancia_centimos)),
            clave_grupo=clave_grupo,
            importe_comparable=importe_comparable,
            aviso_signo=aviso_signo,
        )

    filas: list[dict] = []
    emparejadas = 0
    sin_pareja: list[tuple[dict, Decimal | None, date | None]] = []
    # Resumen por grupo para el aviso: valor visible → [parejas, solo
    # principal, solo secundaria], en orden de primera aparición.
    resumen_grupos: dict[tuple, list] = {}

    def anotar_grupo(clave: tuple | None, valor: object, posicion: int) -> None:
        if grupo_principal is None:
            return
        entrada = resumen_grupos.setdefault(clave or ("vacio",), [valor, 0, 0, 0])
        entrada[posicion] += 1

    for fila, cantidad, dia in principales:
        clave_fila = clave_grupo(fila, grupo_principal)
        mejor: int | None = None
        mejor_clave: tuple[Decimal, int, int] | None = None
        comparable = importe_comparable(fila, cantidad)
        if comparable is not None and clave_fila is not None:
            for indice in sorted(libres_por_grupo.get(clave_fila, ())):
                _, otra_cantidad, otro_dia = secundarias[indice]
                if otra_cantidad is None:
                    continue
                diferencia_centimos = abs(comparable + otra_cantidad) * 100
                if diferencia_centimos > tolerancia_centimos:
                    continue
                diferencia_dias = 0
                if fecha_principal is not None:
                    if dia is None or otro_dia is None:
                        continue
                    diferencia_dias = abs((dia - otro_dia).days)
                    if diferencia_dias > tolerancia_dias:
                        continue
                clave = (diferencia_centimos, diferencia_dias, indice)
                if mejor_clave is None or clave < mejor_clave:
                    mejor, mejor_clave = indice, clave
        nueva = dict(fila)
        if mejor is not None:
            libres.discard(mejor)
            if clave_fila is not None:
                libres_por_grupo[clave_fila].discard(mejor)
            emparejadas += 1
            otra = secundarias[mejor][0]
            for columna, nombre_salida in traidas:
                nueva[nombre_salida] = otra.get(columna.nombre)
            nueva[nombre_esta_en] = etiquetas["etiqueta_ambas"]
            anotar_grupo(clave_fila, fila.get(grupo_principal or ""), 1)
        else:
            sin_pareja.append((fila, cantidad, dia))
            for _, nombre_salida in traidas:
                nueva[nombre_salida] = None
            nueva[nombre_esta_en] = etiquetas["etiqueta_principal"]
            anotar_grupo(clave_fila, fila.get(grupo_principal or ""), 2)
        filas.append(nueva)
    for indice in sorted(libres):
        otra = secundarias[indice][0]
        nueva = {nombre: None for nombre in principal.nombres()}
        if grupo_principal is not None and grupo_secundaria is not None:
            # La fila que solo está en la secundaria enseña su grupo en
            # la columna de grupo de la principal, para reconocerla.
            nueva[grupo_principal] = otra.get(grupo_secundaria)
            anotar_grupo(clave_grupo(otra, grupo_secundaria), otra.get(grupo_secundaria), 3)
        for columna, nombre_salida in traidas:
            nueva[nombre_salida] = otra.get(columna.nombre)
        nueva[nombre_esta_en] = etiquetas["etiqueta_secundaria"]
        filas.append(nueva)
    aviso = (
        f"Conciliadas {emparejadas} parejas uno a uno; quedan "
        f"{len(principales) - emparejadas} solo en la principal y "
        f"{len(libres)} solo en la secundaria. Un cobro que paga varias "
        "facturas no se empareja solo."
    )
    if grupo_principal is not None:
        partes = []
        for valor, parejas, solo_principal, solo_secundaria in list(resumen_grupos.values())[:8]:
            nombre = "sin grupo" if es_vacio(valor) else f"«{valor}»"
            partes.append(
                f"{nombre}: {parejas} conciliadas, {solo_principal} solo "
                f"en la principal, {solo_secundaria} solo en la secundaria"
            )
        resto = len(resumen_grupos) - len(partes)
        if resto > 0:
            partes.append(f"y {resto} grupos más")
        aviso = (
            f"Conciliado por separado para cada valor de «{grupo_principal}» "
            f"({len(resumen_grupos)} grupos; ningún importe se ha cruzado "
            f"entre grupos). " + aviso + " Por grupo: " + "; ".join(partes) + "."
        )
    if signo_importes == "mismo":
        aviso += " Importes comparados con el mismo signo en las dos tablas."
    elif signo_importes == "segun_valor":
        aviso += (
            f" Importes comparados según «{columna_signo}»: "
            f"«{'», «'.join(sorted(valores_signo_cambiado))}» con el signo cambiado."
        )
    if signo_importes in ("contrario", "mismo"):
        # Sugerencia sin ruido: si con el otro signo cuadrarían más
        # parejas de las que han cuadrado, se dice; no se cambia nada.
        libres_alternativos = set(libres)
        potenciales = 0
        for fila, cantidad, dia in sin_pareja:
            if cantidad is None:
                continue
            clave_fila = clave_grupo(fila, grupo_principal)
            if clave_fila is None:
                continue
            for indice in sorted(libres_alternativos):
                fila_secundaria, otra_cantidad, otro_dia = secundarias[indice]
                if (
                    otra_cantidad is None
                    or clave_grupo(fila_secundaria, grupo_secundaria) != clave_fila
                ):
                    continue
                alternativo = cantidad if signo_importes == "mismo" else -cantidad
                if abs(alternativo + otra_cantidad) * 100 > tolerancia_centimos:
                    continue
                if fecha_principal is not None and (
                    dia is None or otro_dia is None or abs((dia - otro_dia).days) > tolerancia_dias
                ):
                    continue
                potenciales += 1
                libres_alternativos.discard(indice)
                break
        if potenciales >= 2 and potenciales > emparejadas:
            otro = (
                "el mismo signo en las dos tablas"
                if signo_importes == "contrario"
                else ("el signo contrario en la otra tabla")
            )
            aviso += (
                f" Parece que los importes vienen con {otro}: "
                f"{potenciales} parejas más cuadrarían cambiando "
                "«Cómo vienen los importes» en este paso."
            )
    avisos = (aviso,)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores), avisos=avisos)


