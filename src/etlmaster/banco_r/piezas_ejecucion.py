"""Validación y ejecución de las piezas estadísticas."""

import math
from typing import Any

from etlmaster.dominio.tipos import Tabla, convertir, es_vacio

from .piezas_catalogo import SEMILLA_DEFECTO_ESTADISTICA
from .piezas_codigo_r import (
    _canon_si_no,
    _resolver_parametros,
    _validar_semilla,
    entrada_estadistica,
)
from .piezas_generadores_r import _hueco, codigo_r_estadistico

# -- Validación contra la tabla y cuentas ----------------------------------


def _etiqueta(valor: Any) -> str:
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, float) and valor == int(valor):
        return str(int(valor))
    # Misma canonicalización sí/no que el .texto del R generado.
    return _canon_si_no(str(valor))


def _columnas_elegidas(entrada: dict, parametros: dict) -> list[tuple[dict, str]]:
    elegidas = []
    for campo in entrada["campos"]:
        valor = parametros.get(campo["clave"])
        if campo["tipo"] == "columna" and valor:
            elegidas.append((campo, valor))
        elif campo["tipo"] == "columnas":
            elegidas.extend((campo, nombre) for nombre in valor or [])
    return elegidas


def _validar_tabla(
    tabla: Tabla, entrada: dict, parametros: dict
) -> tuple[int, int, list[dict], tuple[str, ...]]:
    """Valida columnas/tipos y reconcilia filas.

    Returns:
        ``(filas_usadas, ausentes, filas_completas, avisos)``: completa es la
        fila con valor en todas las columnas elegidas (en Benford,
        además importe positivo, que es lo que el método usa).

    Raises:
        ValueError: en llano si falta una columna, un valor no encaja
            con el rol pedido o las cuentas no dan para el método.
    """
    elegidas = _columnas_elegidas(entrada, parametros)
    for campo, nombre in elegidas:
        columna = tabla.columna(nombre)
        if columna is None:
            disponibles = ", ".join(f"«{c.nombre}»" for c in tabla.columnas) or "ninguna"
            raise ValueError(
                f"La columna «{nombre}» no está en la tabla que llega a "
                f"«{entrada['titulo']}» (llegan: {disponibles}). Elige otra columna."
            )
        if campo["rol"] in ("numerica", "conteo"):
            if columna.tipo in ("fecha", "fecha_hora", "hora", "email", "url", "si_no"):
                raise ValueError(
                    f"«{campo['etiqueta']}» necesita una columna de cantidades y "
                    f"«{nombre}» es de tipo {columna.tipo}."
                )
            malos = 0
            for fila in tabla.filas:
                valor = fila.get(nombre)
                if es_vacio(valor):
                    continue
                if isinstance(valor, bool):
                    malos += 1
                    continue
                try:
                    numero = _num_de(valor, columna.tipo)
                except (TypeError, ValueError):
                    malos += 1
                    continue
                if campo["rol"] == "conteo" and (numero < 0 or numero != int(numero)):
                    malos += 1
            if malos:
                esperado = "conteos enteros desde 0" if campo["rol"] == "conteo" else "números"
                raise ValueError(
                    f"La columna «{nombre}» tiene {malos} valor(es) que no son "
                    f"{esperado}: no se calcula un contraste obviándolos."
                )
    nombres = [nombre for _campo, nombre in elegidas]
    completas = [
        fila for fila in tabla.filas if all(not es_vacio(fila.get(nombre)) for nombre in nombres)
    ]
    avisos: list[str] = []
    hueco = _hueco(entrada)
    if hueco == "benford":
        nombre = parametros["columna_valor"]
        tipo_benford = tabla.columna(nombre).tipo if tabla.columna(nombre) else "numero"
        no_positivos = sum(1 for fila in completas if _num_de(fila[nombre], tipo_benford) <= 0)
        vacios = len(tabla.filas) - len(completas)
        completas = [fila for fila in completas if _num_de(fila[nombre], tipo_benford) > 0]
        if no_positivos or vacios:
            partes = []
            if no_positivos:
                partes.append(
                    f"{no_positivos} con importe cero o negativo (no positivo: "
                    "Benford solo usa importes positivos)"
                )
            if vacios:
                partes.append(f"{vacios} con el importe vacío")
            avisos.append(
                f"De {len(tabla.filas)} filas se usan {len(completas)}: "
                + " y ".join(partes)
                + " quedan fuera."
            )
    if hueco == "arbol_decision":
        # Caso nuevo: respuesta vacía y predictoras completas. No
        # entrena, pero se predice y sale en la tabla; no es una
        # fila «fuera». Fuera quedan solo las de predictoras ausentes.
        respuesta = parametros["columna_respuesta"]
        predictoras = parametros.get("columnas_predictoras") or []
        sin_respuesta = sum(
            1
            for fila in tabla.filas
            if es_vacio(fila.get(respuesta))
            and all(not es_vacio(fila.get(nombre)) for nombre in predictoras)
        )
        fuera = len(tabla.filas) - len(completas) - sin_respuesta
        if sin_respuesta:
            avisos.append(
                f"{sin_respuesta} fila(s) sin respuesta en «{respuesta}» "
                "se predicen como casos nuevos: no entrenan el árbol ni "
                "cuentan en el acierto, y salen en la tabla con su "
                "predicción."
            )
        if fuera:
            avisos.append(
                f"{fuera} de {len(tabla.filas)} filas quedaron fuera por "
                "valores ausentes en las columnas que explican; el árbol "
                "usa solo las completas."
            )
    if hueco == "arima" and parametros.get("columna_tiempo"):
        avisos.extend(_avisos_huecos_arima(completas, parametros["columna_tiempo"]))
    if hueco == "red_relaciones":
        origen, destino = parametros["columna_origen"], parametros["columna_destino"]
        autobucles = sum(
            1 for fila in completas if _etiqueta(fila[origen]) == _etiqueta(fila[destino])
        )
        if autobucles:
            avisos.append(
                f"Hay {autobucles} "
                + (
                    "relación de un nodo consigo mismo (autobucle)"
                    if autobucles == 1
                    else "relaciones de un nodo consigo mismo (autobucles)"
                )
                + ": "
                "cuentan en la cifra «autobucles» y no en la densidad, que "
                "mide relaciones entre nodos distintos."
            )
    _validar_cuentas(
        entrada,
        parametros,
        completas,
        len(tabla.filas),
        {c.nombre: c.tipo for c in tabla.columnas},
    )
    return len(completas), len(tabla.filas) - len(completas), completas, tuple(avisos)


def _tipo_numerico_estadistico(tipo: str | None) -> str:
    return tipo if tipo in ("entero", "numero", "porcentaje", "duracion") else "numero"


def _num_de(valor: Any, tipo: str | None) -> float:
    return float(convertir(valor, _tipo_numerico_estadistico(tipo)))  # type: ignore[arg-type]


def _nums(filas: list[dict], nombre: str, tipo: str | None = None) -> list[float]:
    return [_num_de(fila[nombre], tipo) for fila in filas]


def _txts(filas: list[dict], nombre: str) -> list[str]:
    return [_etiqueta(fila[nombre]) for fila in filas]


def _exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise ValueError(mensaje)


def _avisos_huecos_arima(filas: list[dict], nombre_tiempo: str) -> list[str]:
    """Huecos temporales: sin aviso, ARIMA los comprime como pasos seguidos."""
    from datetime import datetime

    # Tiempo numérico (año, mes, índice): huecos en esas unidades.
    numeros: list[float] = []
    for fila in filas:
        try:
            numeros.append(float(convertir(fila.get(nombre_tiempo), "numero")))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            numeros = []
            break
    if numeros:
        unicos_num = sorted(set(numeros))
        if len(unicos_num) < 3:
            return []
        pasos_num = [b - a for a, b in zip(unicos_num, unicos_num[1:], strict=False) if b > a]
        if not pasos_num:
            return []
        paso_num = min(pasos_num)
        huecos_num = [
            f"entre {_etiqueta(a)} y {_etiqueta(b)}"
            for a, b in zip(unicos_num, unicos_num[1:], strict=False)
            if b - a > paso_num
        ]
        if not huecos_num:
            return []
        return [
            f"La serie tiene huecos de tiempo ({'; '.join(huecos_num[:5])}): "
            f"el paso habitual es de {_etiqueta(paso_num)} y ahí falta más. "
            "ARIMA trata cada fila como el paso siguiente, así que el hueco "
            "se comprime: rellena los periodos que faltan o tenlo en cuenta "
            "al leer la previsión."
        ]
    momentos = []
    for fila in filas:
        texto = str(fila.get(nombre_tiempo) or "").strip()
        momento = None
        for tipo in ("fecha_hora", "fecha"):
            try:
                convertido = convertir(texto, tipo)
            except ValueError:
                continue
            momento = datetime.fromisoformat(str(convertido)).date()
            break
        if momento is None:
            return [
                "La columna de tiempo trae valores que no se leen ni como "
                "número (año, mes o índice) ni como fecha: revisa esa "
                "columna para que la serie se ordene de verdad."
            ]
        momentos.append(momento)
    unicos = sorted(set(momentos))
    if len(unicos) < 3:
        return []
    pasos = [(b - a).days for a, b in zip(unicos, unicos[1:], strict=False) if (b - a).days > 0]
    if not pasos:
        return []
    paso = min(pasos)
    huecos = [
        f"entre {a.isoformat()} y {b.isoformat()}"
        for a, b in zip(unicos, unicos[1:], strict=False)
        if (b - a).days > paso
    ]
    if not huecos:
        return []
    return [
        f"La serie tiene huecos de tiempo ({'; '.join(huecos[:5])}): "
        f"el paso habitual es de {paso} "
        f"{'día' if paso == 1 else 'días'} y ahí falta más. ARIMA trata "
        "cada fila como el paso siguiente, así que el hueco se comprime: "
        "rellena los periodos que faltan o tenlo en cuenta al leer la previsión."
    ]


def _validar_cuentas(
    entrada: dict,
    p: dict,
    filas: list[dict],
    filas_entrada: int,
    tipos: dict[str, str] | None = None,
) -> None:
    tipos = tipos or {}
    hueco, n, titulo = _hueco(entrada), len(filas), entrada["titulo"]
    # Roles binarios: como mucho dos valores entre las filas completas.
    for campo, nombre in _columnas_elegidas(entrada, p):
        if campo["rol"] == "binaria" and filas:
            distintos = sorted(set(_txts(filas, nombre)))
            _exigir(
                len(distintos) <= 2,
                f"«{campo['etiqueta']}» («{nombre}») tiene {len(distintos)} valores "
                f"distintos ({', '.join(distintos[:5])}) y «{titulo}» espera dos.",
            )
    if hueco in ("muestra_auditoria", "potencia"):
        if hueco == "potencia":
            _exigir(p["efecto"] != 0, "El efecto a detectar no puede ser 0 en «Potencia».")
            if p["diseno"] == "proporciones":
                destino = p["proporcion_base"] + p["efecto"]
                _exigir(
                    0 < destino < 1,
                    "La proporción de partida más el efecto debe quedar entre 0 y 1.",
                )
        else:
            poblacion = p.get("poblacion") or filas_entrada
            _exigir(poblacion >= 1, "La población de la muestra de auditoría debe ser al menos 1.")
            if p.get("tamano_muestra"):
                _exigir(
                    p["tamano_muestra"] <= poblacion,
                    "La muestra ya revisada no puede superar la población.",
                )
                _exigir(
                    p["errores_encontrados"] <= p["tamano_muestra"],
                    "Los errores encontrados no pueden superar la muestra revisada.",
                )
        return
    _exigir(n >= 2, f"«{titulo}» necesita al menos 2 filas completas y hay {n}.")

    # Constantes que sí se calculan: todo éxito en binomial/A-B, conteo
    # fijo en Poisson, efecto o error fijos en meta-análisis, nadie
    # cambia en McNemar y cambio fijo en pareadas. Rechazarlas era
    # decir «no se puede» de un resultado perfectamente definido.
    constantes_validas = {
        "binomial": {"columna"},
        "intervalo_proporcion": {"columna"},
        "poisson": {"columna_respuesta", "columna_exposicion"},
        "meta_analisis": {"columna_efecto", "columna_error_estandar", "columna_estudio"},
        "mcnemar": {"columna_antes", "columna_despues"},
        "ab": {"columna_resultado"},
        "pareadas": {"columna_antes", "columna_despues"},
    }.get(hueco, set())
    if hueco not in ("benford", "red_relaciones", "control_proceso", "arima"):
        for campo, nombre in _columnas_elegidas(entrada, p):
            if campo["clave"] in ("columna_grupo", "columna_origen", "columna_destino"):
                continue
            if campo["clave"] in constantes_validas:
                continue
            valores = {_etiqueta(fila[nombre]) for fila in filas}
            if len(valores) <= 1:
                raise ValueError(
                    f"La columna «{nombre}» es constante en las filas usadas "
                    f"(siempre «{next(iter(valores), '')}»): no varía y así "
                    f"«{titulo}» no se puede calcular. Elige otra columna o "
                    "revisa los datos."
                )
    if hueco == "ancova":
        por_grupo: dict[str, set[float]] = {}
        for fila in filas:
            por_grupo.setdefault(_etiqueta(fila[p["columna_grupo"]]), set()).add(
                _num_de(fila[p["columna_covariable"]], tipos.get(p["columna_covariable"]))
            )
        if len(por_grupo) >= 2 and all(len(v) == 1 for v in por_grupo.values()):
            raise ValueError(
                f"La covariable «{p['columna_covariable']}» es colineal con "
                "el grupo: dentro de cada grupo vale siempre lo mismo, así "
                "que ajustar por ella es lo mismo que ajustar por el grupo "
                "y no se pueden separar los dos efectos. Elige otra "
                "covariable que varíe dentro de los grupos."
            )

    def grupos(clave="columna_grupo"):
        return sorted(set(_txts(filas, p[clave])))

    def exito_presente(clave_columna, clave_valor="valor_exito"):
        _exigir(
            _etiqueta(p[clave_valor]) in set(_txts(filas, p[clave_columna])),
            f"El valor «{p[clave_valor]}» no aparece en «{p[clave_columna]}»: "
            "revisa cómo se escribe en tus datos.",
        )

    if hueco in ("anova", "ancova", "manova", "mixtos"):
        _exigir(len(grupos()) >= 2, f"«{titulo}» necesita al menos dos grupos con filas.")
        _exigir(n > len(grupos()), f"«{titulo}» necesita más filas que grupos.")
    elif hueco in ("tost", "ab"):
        _exigir(len(grupos()) == 2, f"«{titulo}» compara exactamente dos grupos.")
        for grupo in grupos():
            cuenta = _txts(filas, p["columna_grupo"]).count(grupo)
            _exigir(
                cuenta >= 2,
                f"El grupo «{grupo}» tiene {cuenta} fila(s) completa(s); hacen falta 2.",
            )
        if hueco == "ab":
            exito_presente("columna_resultado")
    elif hueco == "pareadas":
        _exigir(n >= 3, "Las pareadas necesitan al menos 3 parejas completas.")
        if p.get("columna_clave"):
            claves = _txts(filas, p["columna_clave"])
            _exigir(
                len(set(claves)) == len(claves),
                "La columna clave repite valores: cada pareja, una fila.",
            )
    elif hueco in ("logistica", "binomial", "intervalo_proporcion"):
        exito_presente("columna_respuesta" if hueco == "logistica" else "columna")
    elif hueco == "mcnemar":
        _exigir(
            _etiqueta(p["valor_exito"]) in set(_txts(filas, p["columna_antes"]))
            or _etiqueta(p["valor_exito"]) in set(_txts(filas, p["columna_despues"])),
            f"El valor «{p['valor_exito']}» no aparece ni en "
            f"«{p['columna_antes']}» ni en «{p['columna_despues']}»: "
            "revisa cómo se escribe en tus datos.",
        )
        _exigir(n >= 3, "McNemar necesita al menos 3 parejas completas.")
    elif hueco == "poisson":
        if p.get("columna_exposicion"):
            _exigir(
                all(
                    v > 0
                    for v in _nums(
                        filas, p["columna_exposicion"], tipos.get(p["columna_exposicion"])
                    )
                ),
                "La exposición debe ser mayor que 0 en todas las filas usadas.",
            )
    elif hueco == "moderacion":
        _exigir(n >= 5, "La moderación necesita al menos 5 filas completas.")
        _exigir(
            len(set(_nums(filas, p["columna_x"], tipos.get(p["columna_x"])))) >= 2,
            "La columna X no varía.",
        )
        _exigir(len(set(_txts(filas, p["columna_moderadora"]))) >= 2, "La moderadora no varía.")
    elif hueco in ("arbol_decision", "random_forest"):
        _exigir(n >= 10, f"«{titulo}» necesita al menos 10 filas completas para guardar prueba.")
        if hueco == "arbol_decision":
            _exigir(
                n <= 20_000,
                "«Predecir con reglas sí/no (árbol de decisión)» admite hasta "
                "20.000 filas completas y llegan más: filtra o agrupa antes "
                "para no esperar de más.",
            )
            valor_prob = (p.get("valor_probabilidad") or "").strip()
            if valor_prob and p["tarea"] == "clasificacion":
                categorias = sorted(set(_txts(filas, p["columna_respuesta"])))
                _exigir(
                    _etiqueta(valor_prob) in categorias,
                    f"El valor «{valor_prob}» no aparece en "
                    f"«{p['columna_respuesta']}» (hay: {', '.join(categorias)}): "
                    "escribe uno de esos o déjalo vacío.",
                )
        if p["tarea"] == "clasificacion":
            _exigir(
                len(set(_txts(filas, p["columna_respuesta"]))) >= 2,
                "La columna a predecir solo tiene una categoría.",
            )
    elif hueco == "agrupar_densidad":
        _exigir(n >= 3, f"«{titulo}» necesita al menos 3 filas completas.")
        _exigir(
            n <= 3_000,
            "«Agrupar por densidad (DBSCAN)» admite hasta 3.000 filas "
            "completas, porque las distancias se calculan por parejas, y "
            "llegan más: filtra o agrupa antes para no esperar de más.",
        )
        for nombre in p["columnas"]:
            _exigir(
                len(set(_nums(filas, nombre, tipos.get(nombre)))) >= 2,
                f"La columna «{nombre}» no varía.",
            )
    elif hueco in ("clustering", "pca", "mide_bien", "icc", "mediacion"):
        _exigir(n >= 3, f"«{titulo}» necesita al menos 3 filas completas.")
        if hueco == "clustering":
            _exigir(
                p["numero_segmentos"] < n,
                "El número de segmentos debe ser menor que las filas usadas.",
            )
        if hueco in ("clustering", "pca"):
            for nombre in p["columnas"]:
                _exigir(
                    len(set(_nums(filas, nombre, tipos.get(nombre)))) >= 2,
                    f"La columna «{nombre}» no varía.",
                )
    elif hueco == "bland_altman":
        _exigir(n >= 3, "Bland-Altman necesita al menos 3 parejas completas.")
    elif hueco == "arima":
        _exigir(n >= 8, "ARIMA necesita al menos 8 valores completos en la serie.")
        if p["periodo_estacional"] > 1:
            _exigir(
                p["periodo_estacional"] < n, "El periodo estacional debe ser menor que la serie."
            )
    elif hueco == "supervivencia":
        _exigir(
            all(v >= 0 for v in _nums(filas, p["columna_tiempo"], tipos.get(p["columna_tiempo"]))),
            "El tiempo no puede ser negativo.",
        )
        exito_presente("columna_evento", "valor_evento")
    elif hueco == "control_proceso":
        _exigir(n >= 5, "El control de proceso necesita al menos 5 valores completos.")
        _exigir(p["tamano_subgrupo"] <= n, "El subgrupo no puede ser mayor que las filas usadas.")
        inferior, superior = p.get("limite_inferior"), p.get("limite_superior")
        _exigir(
            (inferior is None) == (superior is None),
            "La tolerancia necesita los dos límites, inferior y superior, o ninguno.",
        )
        if inferior is not None:
            _exigir(inferior < superior, "La tolerancia inferior debe ser menor que la superior.")
    elif hueco == "benford":
        _exigir(n >= 5, "Benford necesita al menos 5 importes positivos.")
    elif hueco == "meta_analisis":
        _exigir(
            all(
                v > 0
                for v in _nums(
                    filas, p["columna_error_estandar"], tipos.get(p["columna_error_estandar"])
                )
            ),
            "El error estándar debe ser mayor que 0 en cada estudio.",
        )
    elif hueco == "red_relaciones" and p.get("columna_peso"):
        _exigir(
            all(v >= 0 for v in _nums(filas, p["columna_peso"], tipos.get(p["columna_peso"]))),
            "El peso no puede ser negativo.",
        )


def _grafico_arima(
    tabla: Tabla, parametros: dict, tabla_resultado: dict
) -> dict[str, Any] | None:
    """Gráfico de previsión ARIMA con su banda, forma de la serie.

    Misma forma que ``serie_temporal`` (``serie_prevision``: histórico
    «valor», previsión «previsión», banda por paso futuro) para que la
    inspección lo pinte sin lógica nueva. La previsión y la banda
    salen de la tabla resultado tal cual —sin recalcular—: las cifras
    de la banda son las de la tabla y las de la cifra. El histórico es
    la serie de entrada ordenada como la ordenó R (tiempo numérico si
    todo es número; si no, fecha/hora; sin valor o sin tiempo legible,
    fuera). Sin tabla de previsión reconocible no hay gráfico: no se
    inventa ninguno.
    """
    from datetime import datetime, timedelta
    from statistics import median

    filas_resultado = tabla_resultado.get("filas")
    if not isinstance(filas_resultado, list) or not filas_resultado:
        return None
    previsiones: list[tuple[float, float, float]] = []
    for fila in filas_resultado:
        if not isinstance(fila, dict):
            return None
        valores = []
        for clave in ("prevision", "intervalo_min", "intervalo_max"):
            valor = fila.get(clave)
            if isinstance(valor, bool) or not isinstance(valor, int | float):
                return None
            if not math.isfinite(float(valor)):
                return None
            valores.append(valor)
        previsiones.append((valores[0], valores[1], valores[2]))

    nombre_valor = parametros.get("columna_valor") or ""
    nombre_tiempo = parametros.get("columna_tiempo") or ""
    columna_valor = tabla.columna(nombre_valor)
    if columna_valor is None:
        return None
    completas = [
        fila
        for fila in tabla.filas
        if not es_vacio(fila.get(nombre_valor))
        and (not nombre_tiempo or not es_vacio(fila.get(nombre_tiempo)))
    ]
    if not completas:
        return None

    def numero(valor: float) -> int | float:
        return int(valor) if float(valor) == int(valor) else float(valor)

    # Orden como en R: tiempo numérico manda si todo es número; si no,
    # fecha/hora y lo no legible queda fuera de la serie.
    claves: list[float | None] = [float(i) for i in range(len(completas))]
    fechas: list[Any] = [None] * len(completas)
    es_fecha = False
    if nombre_tiempo:
        numericas: list[float] = []
        for fila in completas:
            try:
                numericas.append(
                    float(convertir(fila.get(nombre_tiempo), "numero"))  # type: ignore[arg-type]
                )
            except (TypeError, ValueError):
                numericas = []
                break
        if numericas:
            claves = list(numericas)
        else:
            es_fecha = True
            claves = []
            for fila in completas:
                texto = str(fila.get(nombre_tiempo) or "").strip()
                momento = None
                for tipo in ("fecha_hora", "fecha"):
                    try:
                        convertido = convertir(texto, tipo)
                    except ValueError:
                        continue
                    momento = datetime.fromisoformat(str(convertido))
                    break
                fechas.append(momento)
                claves.append(
                    None
                    if momento is None
                    else momento.toordinal()
                    + (momento.hour * 3600 + momento.minute * 60 + momento.second)
                    / 86400
                )
    ordenadas = sorted(
        (
            (clave, indice, fila)
            for indice, (clave, fila) in enumerate(zip(claves, completas, strict=True))
            if clave is not None
        ),
        key=lambda trio: (trio[0], trio[1]),
    )
    if not ordenadas:
        return None
    puntos: list[dict[str, Any]] = []
    for posicion, (_clave, _indice, fila) in enumerate(ordenadas, 1):
        puntos.append(
            {
                "x": _etiqueta(fila.get(nombre_tiempo)) if nombre_tiempo else str(posicion),
                "y": numero(_num_de(fila[nombre_valor], columna_valor.tipo)),
                "serie": "valor",
            }
        )
    claves_ordenadas = [clave for clave, _i, _f in ordenadas]
    diferencias = [
        b - a for a, b in zip(claves_ordenadas, claves_ordenadas[1:], strict=False)
    ]
    paso_tipico = median(diferencias) if diferencias else 1.0
    if paso_tipico <= 0:
        paso_tipico = 1.0
    ultima_fecha = fechas[ordenadas[-1][1]] if es_fecha else None
    usadas = {str(punto["x"]) for punto in puntos}
    banda: list[dict[str, Any]] = []
    for paso, (prevision, minimo, maximo) in enumerate(previsiones, 1):
        if es_fecha and ultima_fecha is not None:
            etiqueta = (
                ultima_fecha + timedelta(days=round(paso_tipico) * paso)
            ).date().isoformat()
        elif nombre_tiempo:
            etiqueta = _etiqueta(numero(claves_ordenadas[-1] + paso_tipico * paso))
        else:
            etiqueta = str(len(puntos) + paso)
        # La banda se empareja por etiqueta: una futura que repita una
        # histórica (tiempo repetido o paso cero) se distingue.
        while etiqueta in usadas:
            etiqueta += " · previsión"
        usadas.add(etiqueta)
        puntos.append({"x": etiqueta, "y": prevision, "serie": "previsión"})
        banda.append({"x": etiqueta, "min": minimo, "max": maximo})
    return {
        "tipo": "serie_prevision",
        "columna_x": nombre_tiempo or "paso",
        "columna_y": nombre_valor,
        "puntos": puntos,
        "banda": banda,
    }


def _resultado(
    entrada: dict,
    parametros: dict,
    semilla: int,
    codigo: str,
    estado: str,
    filas_entrada: int,
    filas_usadas: int,
    ausentes: int,
    tabla: dict | None = None,
    cifra: dict | None = None,
    avisos_extra: tuple[str, ...] = (),
    aviso_ausentes: bool = True,
    grafico: dict | None = None,
    texto: str | None = None,
) -> dict[str, Any]:
    """Dict de resultado compatible con el banco (ver ``_resultado_base``)."""
    avisos = list(avisos_extra)
    if ausentes and aviso_ausentes:
        avisos.append(
            f"{ausentes} de {filas_entrada} filas quedaron fuera por valores "
            "ausentes en las columnas elegidas; el resultado usa solo las completas."
        )
    resumen = {
        "al_dia": f"{entrada['titulo']} · {filas_usadas} filas usadas",
        "espera_r": f"en espera: falta R para «{entrada['titulo']}»",
        "no_disponible_hasta_fijar": (
            f"no disponible hasta fijar el paquete {entrada['paquete']} "
            "(binario CRAN con versión y huella)"
        ),
        "comodin_declarado": f"comodín declarado: «{entrada['titulo']}» va por «Mi código R»",
    }[estado]
    return {
        "tipo": entrada["id"],
        "titulo": entrada["titulo"],
        "forma": entrada["forma"],
        "variante_de": entrada["variante_de"],
        "estado": estado,
        "tabla": tabla,
        "tabla_coeficientes": None,
        "cifra": cifra,
        "grafico": grafico,
        "texto": texto,
        "avisos": avisos,
        "supuestos": list(entrada["avisos_interpretacion"]),
        "filas_entrada": filas_entrada,
        "filas_salida": len(tabla.get("filas", [])) if isinstance(tabla, dict) else 0,
        "filas_usadas": filas_usadas,
        "ausentes": ausentes,
        "resumen": resumen,
        "error": None,
        "codigo_tocado": False,
        "espera_r": estado == "espera_r",
        "sin_contraste_r": estado != "al_dia",
        "semilla": semilla,
        "codigo_r": codigo,
        "paquete": entrada["paquete"],
        "estado_cobertura": entrada["estado_cobertura"],
        "tanda": entrada["tanda"],
        "parametros": parametros,
    }


def ejecutar_estadistica(
    tabla: Tabla,
    tipo: str,
    parametros: dict | None = None,
    motor_r: Any = None,
    semilla: int = SEMILLA_DEFECTO_ESTADISTICA,
) -> dict[str, Any]:
    """Ejecuta una pieza o variante sobre una tabla.

    Args:
        tabla: tabla que llega a la pieza.
        tipo: id del catálogo o hueco sin prefijo (``"anova"``).
        parametros: valores de los ``campos`` de la entrada.
        motor_r: motor con ``ejecutar_codigo_banco(tabla, codigo,
            semilla)`` (p. ej. ``r_externo.MotorRscript``) o ``None``
            si no hay R.
        semilla: semilla visible para lo aleatorio.

    Returns:
        Dict de resultado compatible con el banco. ``estado`` es
        ``"al_dia"`` con tabla/cifra de R, ``"espera_r"`` sin motor
        (sin contraste inventado en Python), ``"no_disponible_hasta_fijar"``
        en tanda 3 sin versión/huella fijadas, o ``"comodin_declarado"``
        en los 3 comodines. En todos, cuentas reconciliadas:
        ``filas_entrada = filas_usadas + ausentes``.

    Raises:
        TypeError: si la tabla, el tipo, los parámetros, la semilla o
            el motor no tienen el tipo debido.
        ValueError: en llano si la configuración o los datos no valen,
            o si el motor R devuelve un resultado que no se entiende.
            Los errores del propio código R en el motor se propagan.
    """
    if not isinstance(tabla, Tabla):
        raise TypeError(f"«tabla» debe ser una Tabla; se ha recibido {type(tabla).__name__}.")
    entrada = entrada_estadistica(tipo)
    semilla = _validar_semilla(semilla)
    filas_entrada = len(tabla.filas)

    if entrada["forma"] == "comodin":
        resueltos = _resolver_parametros(entrada, parametros, estricto=False)
        for _campo, nombre in _columnas_elegidas(entrada, resueltos):
            if tabla.columna(nombre) is None:
                raise ValueError(f"La columna «{nombre}» no está en la tabla que llega.")
        codigo = codigo_r_estadistico(entrada["id"], resueltos, semilla)
        return _resultado(
            entrada,
            resueltos,
            semilla,
            codigo,
            "comodin_declarado",
            filas_entrada,
            filas_entrada,
            0,
            avisos_extra=(
                "Caso muy específico sin cobertura guiada: se abre «Mi código R» "
                "con el ejemplo comentado de esta entrada.",
            ),
        )

    resueltos = _resolver_parametros(entrada, parametros, estricto=True)
    filas_usadas, ausentes, _completas, avisos_validacion = _validar_tabla(
        tabla, entrada, resueltos
    )
    # Benford y el árbol ya declaran sus cuentas fila a fila arriba.
    aviso_ausentes = _hueco(entrada) not in ("benford", "arbol_decision")
    codigo = codigo_r_estadistico(entrada["id"], resueltos, semilla)

    fijado = bool(entrada["version_paquete"] and entrada["sha256_paquete"])
    if entrada["origen_paquete"] == "cran_cerrado" and not fijado:
        return _resultado(
            entrada,
            resueltos,
            semilla,
            codigo,
            "no_disponible_hasta_fijar",
            filas_entrada,
            filas_usadas,
            ausentes,
            aviso_ausentes=aviso_ausentes,
            avisos_extra=avisos_validacion
            + (
                f"«{entrada['titulo']}» necesita el paquete {entrada['paquete']} de "
                "CRAN y aún no está fijado con versión y huella en el catálogo "
                "cerrado: se declara no disponible en vez de compilar o fingir "
                "el cálculo. El código R ya está generado para cuando se fije.",
            ),
        )

    aviso_sin_r = (
        "Sin contraste: falta R en este equipo. Las cuentas de filas ya están "
        "comprobadas y el código R de la pieza está generado; pulsa "
        "el enlace oficial de CRAN de este aviso para descargar la "
        "última versión de R, instálala y pulsa «Comprobar R» para calcularlo."
    )
    if motor_r is None:
        return _resultado(
            entrada,
            resueltos,
            semilla,
            codigo,
            "espera_r",
            filas_entrada,
            filas_usadas,
            ausentes,
            aviso_ausentes=aviso_ausentes,
            avisos_extra=avisos_validacion + (aviso_sin_r,),
        )
    ejecutar = getattr(motor_r, "ejecutar_codigo_banco", None)
    if not callable(ejecutar):
        raise TypeError("«motor_r» debe tener ejecutar_codigo_banco(tabla, codigo, semilla).")
    try:
        generado = getattr(motor_r, "ejecutar_codigo_generado_banco", None)
        if callable(generado):
            paquetes = [
                trozo.strip().split()[0]
                for trozo in str(entrada.get("paquete") or "").replace("+", ",").split(",")
                if trozo.strip()
            ]
            salida = generado(tabla, codigo, semilla, paquetes)
        else:
            salida = ejecutar(tabla, codigo, semilla)
    except ValueError as error:
        if "R no encontrado" in str(error):
            return _resultado(
                entrada,
                resueltos,
                semilla,
                codigo,
                "espera_r",
                filas_entrada,
                filas_usadas,
                ausentes,
                aviso_ausentes=aviso_ausentes,
                avisos_extra=avisos_validacion + (aviso_sin_r, str(error)),
            )
        raise
    if not isinstance(salida, dict) or not isinstance(salida.get("tabla"), dict):
        raise ValueError(
            f"El motor R no ha devuelto una tabla que se entienda para "
            f"«{entrada['titulo']}»; la pieza no se ha calculado."
        )
    cifra = salida.get("cifra")
    if cifra is not None and not isinstance(cifra, dict):
        raise ValueError(f"La cifra que ha devuelto R para «{entrada['titulo']}» no se entiende.")
    avisos_cifra: list[str] = []
    if isinstance(cifra, dict):
        if cifra.get("separacion_perfecta_1_si"):
            avisos_cifra.append(
                "Hay separación perfecta: una columna (o la combinación) "
                "separa el sí del no sin fallos en tus datos, así que la "
                "razón de probabilidades no es finita y las probabilidades "
                "ajustadas salen pegadas a 0 y 1. Léelo como «separa en "
                "esta muestra», no como certeza para casos nuevos."
            )
        if _hueco(entrada) == "agrupar_densidad":
            if not cifra.get("grupos"):
                avisos_cifra.append(
                    "Ningún grupo con esta distancia: sube la distancia "
                    "máxima entre vecinos o baja el mínimo de vecinos."
                )
            elif cifra.get("grupos") == 1:
                avisos_cifra.append(
                    "Un solo grupo: baja la distancia máxima entre vecinos "
                    "o sube el mínimo de vecinos para separar más."
                )
        if _hueco(entrada) == "arbol_decision" and not cifra.get(
            "divisiones_podado", cifra.get("divisiones")
        ):
            avisos_cifra.append(
                "El árbol no ha dividido: con estas filas y predictoras no "
                "hay un corte que mejore lo bastante (muestra mínima o "
                "predictoras sin señal). Prueba con más filas u otras columnas."
            )
    return _resultado(
        entrada,
        resueltos,
        semilla,
        codigo,
        "al_dia",
        filas_entrada,
        filas_usadas,
        ausentes,
        tabla=salida["tabla"],
        cifra=cifra,
        avisos_extra=avisos_validacion + tuple(avisos_cifra),
        aviso_ausentes=aviso_ausentes,
        texto=salida.get("texto") if isinstance(salida.get("texto"), str) else None,
        grafico=(
            _grafico_arima(tabla, resueltos, salida["tabla"])
            if _hueco(entrada) == "arima"
            else None
        ),
    )
