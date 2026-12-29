"""Entrada de datos a las piezas: tabla, columnas y números."""

from typing import Any

from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    clave_canonica,
    convertir,
    error_valores_que_no_encajan,
    es_vacio,
    etiqueta_grupo,
)

from .grafo import ErrorPiezaBanco, _tabla_a_dict, tabla_de_entrada


def _resultado_base(tipo: str, resumen: str) -> dict[str, Any]:
    return {
        "tipo": tipo,
        "tabla": None,
        # Salida incorrecta: filas que la pieza dejó fuera, con su
        # motivo. Vacía si no dejó ninguna; nunca filas inventadas.
        "tabla_error": None,
        "tabla_coeficientes": None,
        "ecuacion": None,
        "cifra": None,
        "grafico": None,
        "texto": None,
        "avisos": [],
        "supuestos": [],
        "filas_entrada": 0,
        "filas_salida": 0,
        "filas_usadas": 0,
        "ausentes": 0,
        "resumen": resumen,
        "error": None,
        "codigo_tocado": False,
        "espera_r": False,
        "sin_contraste_r": False,
        "semilla": None,
    }


def _columna_o_error(tabla: Tabla, nombre: str, pieza: PiezaBanco) -> Columna:
    columna = tabla.columna(nombre)
    if columna is None:
        disponibles = ", ".join(f"«{c.nombre}»" for c in tabla.columnas) or "ninguna"
        raise ErrorPiezaBanco(
            f"La columna «{nombre}» ya no está en la tabla que llega a "
            f"«{pieza.nombre}» (llegan: {disponibles}). Elige otra columna "
            "en esta pieza; el resto del banco sigue igual."
        )
    return columna


TIPOS_NUMERICOS_BANCO = ("entero", "numero", "porcentaje", "duracion")


def _tipo_numerico(columna: Columna) -> str:
    """Tipo con el que leer un número: el declarado si es numérico.

    Un porcentaje «28,5 %» y una duración «7:30» son números en su
    columna (puntos porcentuales y minutos); leerlos siempre como
    «numero» los rechazaba como si no encajaran.
    """
    return columna.tipo if columna.tipo in TIPOS_NUMERICOS_BANCO else "numero"


def _numero_de(valor: Any, columna: Columna) -> float:
    return float(convertir(valor, _tipo_numerico(columna)))  # type: ignore[arg-type]


def _numeros_de(tabla: Tabla, columna: Columna) -> tuple[list[tuple[dict, float]], int]:
    """Valores numéricos de una columna, con ausentes contados.

    Un valor no vacío que no es número bloquea el cálculo sin cifra:
    ningún agregado obvia valores presentando un total parcial.
    """
    pares: list[tuple[dict, float]] = []
    ausentes = 0
    malos: list[Any] = []
    for fila in tabla.filas:
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            ausentes += 1
            continue
        try:
            convertido = _numero_de(valor, columna)
        except ValueError:
            malos.append(valor)
            continue
        pares.append((fila, convertido))
    if malos:
        raise ErrorPiezaBanco(
            str(error_valores_que_no_encajan(columna.nombre, malos, _tipo_numerico(columna)))
        )
    return pares, ausentes


def _clave_orden_grupo(etiqueta: str, tipo: str = "") -> tuple[int, float, str]:
    """Orden de un grupo según el tipo de su columna.

    Sin tipo, «10:00» iba antes que «7:30» y «05/02/2026» se ordenaba
    como texto: en duración manda los minutos, en fecha el día y en
    porcentaje los puntos, como en el resto de la app.
    """
    if etiqueta == "sin valor":
        return (2, 0.0, "")
    if tipo and tipo != "texto":
        try:
            convertido = convertir(etiqueta, tipo)
        except ValueError:
            convertido = None
        if isinstance(convertido, bool):
            return (0, float(convertido), "")
        if isinstance(convertido, int | float):
            return (0, float(convertido), "")
        if convertido is not None:
            return (0, 0.0, str(convertido).casefold())
    try:
        return (0, float(etiqueta.replace(",", ".")), "")
    except ValueError:
        return (1, 0.0, etiqueta.casefold())


def _entrada_tabla(entradas: list[dict], pieza: PiezaBanco) -> Tabla:
    for entrada in entradas:
        if entrada["cable"].puerto_destino == "tabla":
            tabla = tabla_de_entrada(entrada)
            if tabla is not None:
                return tabla
    raise ErrorPiezaBanco(
        f"A «{pieza.nombre}» todavía no le llega una tabla calculada. "
        "Revisa la pieza anterior: puede estar sin configurar o desactualizada."
    )


def _ejecutar_elegir(pieza: PiezaBanco, contexto: dict) -> dict:
    tabla = contexto.get("tabla_salida")
    nombre_salida = contexto.get("nombre_salida") or pieza.nombre
    if tabla is None:
        raise ErrorPiezaBanco(
            f"La salida «{nombre_salida}» todavía no tiene resultado guardado: "
            "pulsa «▶ Ejecutar» en «3 · Trabajo» y vuelve aquí. "
            "El banco trabaja sobre salidas ya ejecutadas, nunca sobre una muestra."
        )
    resultado = _resultado_base("tabla", f"{len(tabla.filas)} filas · {nombre_salida}")
    resultado["tabla"] = _tabla_a_dict(tabla)
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(tabla.filas)
    resultado["filas_usadas"] = len(tabla.filas)
    if contexto.get("salida_desactualizada"):
        resultado["avisos"].append(
            "La salida tiene cambios sin ejecutar en «3 · Trabajo»: esto es "
            "su último resultado guardado, con su fecha, no el nuevo."
        )
    return resultado


def _instante_comparable(convertido: Any, tipo: str) -> Any:
    """Valor comparable: fecha_hora con zona, como instante UTC."""
    if tipo != "fecha_hora" or not isinstance(convertido, str):
        return convertido
    from datetime import UTC, datetime

    momento = datetime.fromisoformat(convertido)
    if momento.tzinfo is not None:
        return momento.astimezone(UTC).replace(tzinfo=None)
    return momento


def _ejecutar_filtrar(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna = _columna_o_error(tabla, str(parametros.get("columna") or ""), pieza)
    operador = str(parametros.get("operador") or "igual")
    valor_texto = str(parametros.get("valor") or "")
    esperado: Any = None
    if operador not in ("vacio", "no_vacio", "contiene"):
        try:
            esperado = convertir(valor_texto, columna.tipo)
        except ValueError:
            raise ErrorPiezaBanco(
                f"El valor «{valor_texto}» no encaja en la columna "
                f"«{columna.nombre}». Escribe un valor de esa columna o "
                "cambia la comparación."
            ) from None
    quedan: list[dict] = []
    # Salida incorrecta: las que no pasan, con su motivo, como en
    # Trabajo. Entraron = quedan + fuera + ausentes, sin perder
    # ninguna por el camino.
    fuera_filas: list = []
    fuera = 0
    ausentes = 0
    no_encajan: list = []
    for fila in tabla.filas:
        valor = fila.get(columna.nombre)
        if operador == "vacio":
            cumple = es_vacio(valor)
        elif operador == "no_vacio":
            cumple = not es_vacio(valor)
        elif es_vacio(valor):
            ausentes += 1
            fuera_filas.append(
                (fila, f"«{columna.nombre}» va vacío y no se puede comparar.")
            )
            continue
        elif operador == "contiene":
            cumple = valor_texto.casefold() in str(valor).casefold()
        else:
            try:
                actual = convertir(valor, columna.tipo)
            except ValueError:
                no_encajan.append(valor)
                continue
            if operador in ("igual", "distinto"):
                # La misma igualdad que agrupa: según el tipo (correo
                # sin capitalización, fecha en cualquier formato,
                # URL con la ruta exacta). En texto se sigue buscando
                # sin distinguir mayúsculas, como hasta ahora.
                if columna.tipo == "texto":
                    iguales = str(actual).casefold() == str(esperado).casefold()
                else:
                    iguales = clave_canonica(valor, columna.tipo) == clave_canonica(
                        valor_texto, columna.tipo
                    )
                cumple = iguales if operador == "igual" else not iguales
            else:
                # Fecha y hora se compara por instante, no como texto
                # ISO: «10:00+01:00» es antes que «09:30Z» aunque el
                # texto diga lo contrario.
                actual_cmp = _instante_comparable(actual, columna.tipo)
                esperado_cmp = _instante_comparable(esperado, columna.tipo)
                if operador == "mayor":
                    cumple = actual_cmp > esperado_cmp
                elif operador == "mayor_igual":
                    cumple = actual_cmp >= esperado_cmp
                elif operador == "menor":
                    cumple = actual_cmp < esperado_cmp
                else:  # menor_igual
                    cumple = actual_cmp <= esperado_cmp
        if cumple:
            quedan.append(fila)
        else:
            fuera += 1
            fuera_filas.append((fila, "No cumple la condición del filtro."))
    if no_encajan:
        raise ErrorPiezaBanco(
            f"Hay {len(no_encajan)} "
            f"{'valor' if len(no_encajan) == 1 else 'valores'} en "
            f"«{columna.nombre}» que no encaja"
            f"{'' if len(no_encajan) == 1 else 'n'} con su tipo "
            f"(por ejemplo «{no_encajan[0]}»): no se puede comparar sin "
            "inventar si entra o sale. Corrige esos valores o el tipo "
            "de la columna y vuelve a filtrar."
        )
    resultado = _resultado_base("tabla", f"quedan {len(quedan)} de {len(tabla.filas)} filas")
    resultado["tabla"] = _tabla_a_dict(Tabla(tabla.columnas, quedan))
    from etlmaster.trabajo.nodos import FilaError, tabla_errores_con_motivo

    resultado["tabla_error"] = _tabla_a_dict(
        tabla_errores_con_motivo(
            tabla.columnas,
            tuple(
                FilaError(fila, (columna.nombre,), motivo)
                for fila, motivo in fuera_filas
            ),
        )
    )
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(quedan)
    resultado["filas_usadas"] = len(quedan)
    resultado["ausentes"] = ausentes
    # Reconciliación: entraron = quedan + fuera por la condición + ausentes.
    if ausentes:
        resultado["avisos"].append(
            f"De {len(tabla.filas)} filas quedan {len(quedan)}: {fuera} no "
            f"cumplen la condición y {ausentes} tienen «{columna.nombre}» "
            "vacío, así que no se pueden comparar y quedan fuera."
        )
    elif fuera:
        resultado["avisos"].append(
            f"De {len(tabla.filas)} filas quedan {len(quedan)}: {fuera} no cumplen la condición."
        )
    return resultado


def _ejecutar_trasladada(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Ejecuta una pieza guardada trasladada desde Trabajo.

    Las de resumir y detectar ya nacieron en el banco R en su grupo
    de traslado, con su entrada visible y sus campos; las demás
    siguen como alias interno de compatibilidad hasta su grupo. En
    ambos casos la definición conserva id y parámetros y calcula el
    ejecutor de siempre, así que las cifras son las mismas cifra a
    cifra que daba la pieza de Trabajo. Las que necesitan dos tablas
    reciben las dos primeras tablas que llegan por cable, en orden.
    """
    from etlmaster.trabajo.nodos import (
        FilaError,
        ResultadoAccion,
        ejecutar_accion,
        tabla_errores_con_motivo,
    )

    tablas = []
    for entrada in entradas:
        if entrada["cable"].puerto_destino != "tabla":
            continue
        tabla = tabla_de_entrada(entrada)
        if tabla is not None:
            tablas.append(tabla)
    if not tablas:
        raise ErrorPiezaBanco(
            f"A «{pieza.nombre}» todavía no le llega una tabla calculada. "
            "Revisa la pieza anterior: puede estar sin configurar o desactualizada."
        )
    parametros = {
        clave: valor
        for clave, valor in pieza.parametros.items()
        if clave != "compatibilidad_origen"
    }
    # En el editor R, ordenar por urgencia se elige como sí/no; en un
    # flujo guardado de Trabajo viene como booleano. Los dos valen.
    if isinstance(parametros.get("ordenar_urgencia"), str):
        parametros["ordenar_urgencia"] = (
            parametros["ordenar_urgencia"].strip().casefold() in ("si", "sí", "true")
        )
    avisos_extra: list[str] = []
    tablas_ejecutor = tablas
    # Claves principales sin pareja en la segunda tabla (solo
    # comparar esperado y real con dos tablas): su motivo de error
    # debe decir que no tienen pareja, no solo que lo real está
    # vacío, para distinguirlas de una emparejada con la real vacía.
    claves_sin_pareja: set[tuple] = set()
    columnas_clave_union: list[Columna] = []
    if pieza.tipo == "comparar_cantidades" and len(tablas) >= 2:
        # Dos tablas: la principal trae lo esperado y la segunda lo
        # real, emparejadas por la clave que elija la persona. Sin
        # pareja no se inventa la cantidad real: la fila va a la
        # salida de error con su motivo y las de la segunda sin
        # pareja se cuentan en el aviso.
        principal, segunda = tablas[0], tablas[1]
        claves = _columnas_param(pieza, "columnas_clave")
        if not claves:
            raise ErrorPiezaBanco(
                "Con dos tablas, elige las columnas que las emparejan "
                "(por ejemplo el concepto o el código, igual en las dos) "
                "en «Columnas que emparejan las dos tablas»."
            )
        columna_real = str(parametros.get("columna_real") or "")
        columnas_clave_principal = [
            _columna_o_error(principal, nombre, pieza) for nombre in claves
        ]
        columnas_clave_segunda = [
            _columna_o_error(segunda, nombre, pieza) for nombre in claves
        ]
        _columna_o_error(segunda, columna_real, pieza)
        reales: dict[tuple, Any] = {}
        for fila in segunda.filas:
            clave = _clave_grupo(fila, columnas_clave_segunda)
            if clave in reales:
                raise ErrorPiezaBanco(
                    "La segunda tabla repite la clave "
                    + ", ".join(
                        f"«{etiqueta_grupo(fila.get(c.nombre))}»"
                        for c in columnas_clave_segunda
                    )
                    + ": no se sabe cuál de sus cantidades reales manda. "
                    "Deja una fila por clave en la segunda tabla."
                )
            reales[clave] = fila.get(columna_real)
        nombre_real = columna_real
        if nombre_real in {c.nombre for c in principal.columnas}:
            nombre_real = f"{columna_real} (segunda tabla)"
        filas_unidas = []
        emparejadas = 0
        claves_principal = set()
        for fila in principal.filas:
            clave = _clave_grupo(fila, columnas_clave_principal)
            claves_principal.add(clave)
            unida = dict(fila)
            unida[nombre_real] = reales.get(clave)
            if clave in reales:
                emparejadas += 1
            else:
                claves_sin_pareja.add(clave)
            filas_unidas.append(unida)
        columnas_clave_union = columnas_clave_principal
        sin_pareja_principal = len(principal.filas) - emparejadas
        sin_pareja_segunda = sum(
            1 for clave in reales if clave not in claves_principal
        )
        tipo_real = segunda.columna(columna_real).tipo  # type: ignore[union-attr]
        tablas_ejecutor = [
            Tabla(
                tuple(list(principal.columnas) + [Columna(nombre_real, tipo_real)]),
                filas_unidas,
            )
        ]
        parametros["columna_real"] = nombre_real
        avisos_extra.append(
            "Dos tablas emparejadas por "
            + ", ".join(f"«{nombre}»" for nombre in claves)
            + f": {emparejadas} de {len(principal.filas)} filas de la "
            "primera tienen su cantidad real en la segunda."
        )
        if sin_pareja_principal:
            avisos_extra.append(
                f"{sin_pareja_principal} fila(s) de la primera tabla sin "
                "pareja en la segunda van a la salida de error: no se les "
                "ha inventado la cantidad real."
            )
        if sin_pareja_segunda:
            avisos_extra.append(
                f"{sin_pareja_segunda} fila(s) de la segunda tabla no "
                "tienen pareja en la primera y no entran en la "
                "comparación, contadas aquí."
            )
    try:
        resultado_accion = ejecutar_accion(pieza.tipo, parametros, tablas_ejecutor)
    except ValueError as error:
        raise ErrorPiezaBanco(str(error)) from None
    if claves_sin_pareja and resultado_accion.filas_error:
        # El ejecutor solo ve la tabla unida y dice «real vacío»
        # igual sin pareja que emparejada con la real vacía. Aquí,
        # donde se sabe qué claves no emparejaron, el motivo de esas
        # filas nombra la falta de pareja en la segunda tabla.
        columna_esperada = str(parametros.get("columna_esperada") or "")
        filas_error = []
        for error_fila in resultado_accion.filas_error:
            clave = _clave_grupo(error_fila.fila, columnas_clave_union)
            if clave not in claves_sin_pareja:
                filas_error.append(error_fila)
                continue
            descripcion_clave = ", ".join(
                f"«{c.nombre}» = «{etiqueta_grupo(error_fila.fila.get(c.nombre))}»"
                for c in columnas_clave_union
            )
            motivo = (
                "No se puede hacer el arqueo: esta fila no tiene "
                "pareja en la segunda tabla (ninguna fila de la "
                f"segunda tiene {descripcion_clave}), así que no hay "
                "cantidad real para ella y no se le ha inventado. "
                "Sin las dos cantidades no se sabe si cuadra."
            )
            if columna_esperada in error_fila.columnas_malas:
                valor_esperado = error_fila.fila.get(columna_esperada)
                if es_vacio(valor_esperado):
                    motivo += f" Además, «{columna_esperada}» está vacío."
                else:
                    motivo += (
                        f" Además, «{valor_esperado}» en "
                        f"«{columna_esperada}» no es un número."
                    )
            filas_error.append(
                FilaError(error_fila.fila, error_fila.columnas_malas, motivo, error_fila.descartada)
            )
        resultado_accion = ResultadoAccion(
            resultado_accion.tabla,
            tuple(filas_error),
            resultado_accion.avisos,
            resultado_accion.descartadas,
            resultado_accion.detalle_descartadas,
        )
    resultado = _resultado_base(
        "tabla", f"salen {len(resultado_accion.tabla.filas)} filas"
    )
    resultado["tabla"] = _tabla_a_dict(resultado_accion.tabla)
    # Sus filas de error viajan por la salida incorrecta, con su
    # motivo, igual que en Trabajo; antes solo se contaban.
    resultado["tabla_error"] = _tabla_a_dict(
        tabla_errores_con_motivo(
            tablas_ejecutor[0].columnas, resultado_accion.filas_error
        )
    )
    resultado["filas_entrada"] = len(tablas[0].filas)
    resultado["filas_salida"] = len(resultado_accion.tabla.filas)
    resultado["filas_usadas"] = len(tablas[0].filas)
    resultado["avisos"] = avisos_extra + list(resultado_accion.avisos)
    # Solo las de error de verdad: lo descartado a propósito (lo que
    # el filtro dejó fuera) ya lo dice su aviso como descartada y
    # viaja por la salida incorrecta sin llamarse error.
    if resultado_accion.num_errores_reales:
        reales = resultado_accion.num_errores_reales
        resultado["avisos"].append(
            f"{reales} "
            f"{'fila ha ido' if reales == 1 else 'filas han ido'} "
            "a la salida de error de este paso guardado."
        )
    return resultado


def _columnas_param(pieza: PiezaBanco, clave: str) -> list[str]:
    valor = pieza.parametros.get(clave)
    if isinstance(valor, list):
        return [str(campo).strip() for campo in valor if str(campo).strip()]
    return [valor.strip()] if isinstance(valor, str) and valor.strip() else []


def _clave_grupo(fila: dict, columnas: list[Columna]) -> tuple:
    return tuple(
        clave_canonica(fila.get(columna.nombre), columna.tipo) or ("vacio", None)
        for columna in columnas
    )
