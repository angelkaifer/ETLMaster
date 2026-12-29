"""Adaptador de resultados del banco al contrato del Dashboard.

Traduce tabla, gráfico, texto y cifra del banco a piezas del
lienzo, declarando lo que no encaja en vez de inventarlo.
"""

import math
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from .contrato_modelos import (
    _POSICION_DEFECTO,
    _cerca,
    _numero_finito,
    _posicion_de,
    pieza_aviso,
    validar_lote,
    validar_pieza,
)
from .contrato_producir import _POR_PIEZA_BANCO, MAPEO_CATALOGO_BANCO, _pieza, producir_indicador


def mapeo_pieza_banco(tipo_pieza: str) -> dict[str, Any] | None:
    """Entrada del mapeo de una pieza del banco, o ``None`` si no está."""
    entrada = _POR_PIEZA_BANCO.get(tipo_pieza)
    return dict(entrada) if entrada is not None else None


def cuentas_mapeo_banco() -> dict[str, Any]:
    """Cuentas del mapeo: total = directo + adaptador + no encaja."""
    cuentas: dict[str, Any] = {
        "total": len(MAPEO_CATALOGO_BANCO),
        "directo": 0,
        "adaptador": 0,
        "no_encaja": 0,
        "directo_por_tipo": {"tabla": 0, "grafico": 0, "texto": 0},
    }
    for entrada in MAPEO_CATALOGO_BANCO:
        cuentas[entrada["encaje"]] += 1
        if entrada["encaje"] == "directo":
            cuentas["directo_por_tipo"][entrada["tipos_contrato"][0]] += 1
    return cuentas


class _AvisoAdaptador(Exception):
    """El resultado no da una pieza presentable: aviso en su hueco."""

    def __init__(self, motivo: str, texto: str, nivel: str = "ambar") -> None:
        super().__init__(texto)
        self.motivo = motivo
        self.texto = texto
        self.nivel = nivel


def _escalar_json(valor: Any) -> Any:
    """Escalar del banco a JSON: Decimal a número, fecha a texto ISO."""
    if valor is None or isinstance(valor, bool | str):
        return valor
    if isinstance(valor, Decimal):
        if not valor.is_finite():
            raise _AvisoAdaptador(
                "resultado_mal_formado", "El resultado trae un número no finito y no se enseña."
            )
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    if isinstance(valor, datetime | date):
        return valor.isoformat()
    return _numero_finito(valor)


def _json_de_banco(valor: Any, profundidad: int = 0) -> Any:
    if profundidad > 20:
        raise _AvisoAdaptador(
            "resultado_mal_formado", "El resultado viene demasiado anidado y no se enseña."
        )
    if isinstance(valor, list | tuple):
        return [_json_de_banco(elemento, profundidad + 1) for elemento in valor]
    if isinstance(valor, dict):
        salida = {}
        for clave, elemento in valor.items():
            if not isinstance(clave, str) or not clave:
                raise _AvisoAdaptador(
                    "resultado_mal_formado",
                    "El resultado trae claves que no son texto y no se enseña.",
                )
            salida[clave] = _json_de_banco(elemento, profundidad + 1)
        return salida
    try:
        return _escalar_json(valor)
    except _AvisoAdaptador:
        raise
    except ValueError:
        raise _AvisoAdaptador(
            "resultado_mal_formado",
            f"El resultado trae un valor que no encaja en el dashboard "
            f"({type(valor).__name__}) y no se enseña tal cual.",
        ) from None


def _textos_de(resultado: dict, clave: str) -> list[str]:
    valor = resultado.get(clave)
    if valor is None:
        return []
    if not isinstance(valor, list) or any(not isinstance(t, str) for t in valor):
        raise _AvisoAdaptador(
            "resultado_mal_formado", f"Los «{clave}» del resultado no son una lista de textos."
        )
    return [t for t in valor if t.strip()]


def _cuentas_de(resultado: dict) -> dict[str, Any] | None:
    cuentas: dict[str, Any] = {}
    for clave in ("filas_entrada", "filas_salida", "filas_usadas", "ausentes"):
        valor = resultado.get(clave)
        if valor is None:
            cuentas[clave] = None
        elif isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            raise _AvisoAdaptador(
                "resultado_mal_formado",
                f"La cuenta «{clave}» del resultado no es un entero válido.",
            )
        else:
            cuentas[clave] = valor
    return cuentas if any(v is not None for v in cuentas.values()) else None


def _cifra_de(resultado: dict, avisos: list[str]) -> dict[str, Any] | None:
    cifra = resultado.get("cifra")
    if cifra is None:
        return None
    if not isinstance(cifra, dict):
        raise _AvisoAdaptador(
            "resultado_mal_formado", "La cifra del resultado no es un objeto de valores."
        )
    salida: dict[str, Any] = {}
    for clave, valor in cifra.items():
        if not isinstance(clave, str) or not clave:
            raise _AvisoAdaptador(
                "resultado_mal_formado", "La cifra del resultado trae claves que no son texto."
            )
        if isinstance(valor, float) and not math.isfinite(valor):
            salida[clave] = None
            avisos.append(
                f"La cifra «{clave}» no salió finita y se enseña vacía, no como un número."
            )
        elif valor is None or isinstance(valor, bool | str):
            salida[clave] = valor
        else:
            try:
                salida[clave] = _escalar_json(valor)
            except (ValueError, _AvisoAdaptador):
                raise _AvisoAdaptador(
                    "resultado_mal_formado",
                    f"La cifra «{clave}» no es un valor suelto y no se enseña tal cual.",
                ) from None
    return salida or None


def _procedencia(resultado: dict) -> dict[str, Any]:
    avisos = _textos_de(resultado, "avisos")
    resumen = resultado.get("resumen")
    if resumen is not None and not isinstance(resumen, str):
        raise _AvisoAdaptador("resultado_mal_formado", "El resumen del resultado no es texto.")
    return {
        "avisos": avisos,
        "supuestos": _textos_de(resultado, "supuestos"),
        "resumen": resumen if resumen and resumen.strip() else None,
        "cuentas": _cuentas_de(resultado),
        "cifra": _cifra_de(resultado, avisos),
    }


def _tabla_de(resultado: dict, *, exigir_filas: bool) -> dict[str, Any]:
    tabla = resultado.get("tabla")
    if not isinstance(tabla, dict):
        raise _AvisoAdaptador(
            "sin_datos", "Esta pieza todavía no tiene tabla que enseñar en el dashboard."
        )
    columnas = tabla.get("columnas")
    filas = tabla.get("filas")
    if not isinstance(columnas, list) or not columnas:
        raise _AvisoAdaptador(
            "resultado_mal_formado", "La tabla del resultado no trae columnas válidas."
        )
    columnas_json = []
    for columna in columnas:
        if (
            not isinstance(columna, dict)
            or not isinstance(columna.get("nombre"), str)
            or not columna["nombre"].strip()
            or not isinstance(columna.get("tipo"), str)
            or not columna["tipo"].strip()
        ):
            raise _AvisoAdaptador(
                "resultado_mal_formado",
                "Una columna de la tabla del resultado no trae nombre y tipo válidos.",
            )
        columnas_json.append({"nombre": columna["nombre"], "tipo": columna["tipo"]})
    if not isinstance(filas, list):
        raise _AvisoAdaptador(
            "resultado_mal_formado", "Las filas de la tabla del resultado no son una lista."
        )
    if exigir_filas and not filas:
        raise _AvisoAdaptador(
            "sin_datos",
            "Esta tabla no tiene filas, así que no aporta nada en el dashboard. "
            "Revisa la salida o el filtro antes de enseñarla.",
        )
    nombres = {columna["nombre"] for columna in columnas_json}
    filas_json = []
    for fila in filas:
        if not isinstance(fila, dict) or set(fila) != nombres:
            raise _AvisoAdaptador(
                "resultado_mal_formado",
                "Una fila de la tabla no trae exactamente las columnas declaradas.",
            )
        filas_json.append({clave: _json_de_banco(valor) for clave, valor in fila.items()})
    return {"columnas": columnas_json, "filas": filas_json}


# Tipos de gráfico del banco -> subtipo del catálogo cerrado que
# responde a la misma pregunta con los mismos puntos. La tarta y la
# rosquilla se resuelven según las porciones (anillo de dos a seis,
# barras con más) y la pirámide pasa a barras con el valor real de
# cada grupo (su «y» lleva signo solo para dibujar a la izquierda).
# Lo que no está aquí ni en el catálogo (3D, doble eje, inventado)
# no se pinta: aviso en su hueco.
_TIPO_GRAFICO_BANCO_A_CONTRATO = {
    "linea": "linea",
    "barras": "barras",
    "barras_apiladas": "barras_apiladas",
    "anillo": "anillo",
    "dispersion": "dispersion",
    "mapa": "mapa",
    "mapa_calor": "mapa_calor",
    "barras_horizontales": "barras",
    "barras_agrupadas": "barras",
    "area": "linea",
    "embudo": "barras",
    "cascada": "barras",
    "piramide": "barras",
    "residuos": "dispersion",
    "dispersion_recta": "dispersion",
    "histograma": "barras",
    "densidad": "linea",
    "curva_roc": "linea",
    "serie_prevision": "linea",
    # La mediana por grupo como barras; la caja/violín completa
    # queda en los extras y en la tabla exacta.
    "caja_grupo": "barras",
    "violin": "barras",
}


def _grafico_de(resultado: dict) -> dict[str, Any]:
    grafico = resultado.get("grafico")
    if not isinstance(grafico, dict):
        raise _AvisoAdaptador(
            "sin_datos", "Esta pieza todavía no tiene gráfico que enseñar en el dashboard."
        )
    tipo = grafico.get("tipo")
    puntos = grafico.get("puntos")
    if not isinstance(tipo, str) or not tipo.strip():
        raise _AvisoAdaptador(
            "resultado_mal_formado", "El gráfico del resultado no dice de qué tipo es."
        )
    if not isinstance(puntos, list) or not puntos:
        raise _AvisoAdaptador(
            "sin_datos",
            "Este gráfico no tiene puntos que dibujar, así que no aporta nada "
            "en el dashboard. Revisa las columnas o la tabla que le llega.",
        )
    puntos_json = []
    for punto in puntos:
        if not isinstance(punto, dict) or "x" not in punto or "y" not in punto:
            raise _AvisoAdaptador(
                "resultado_mal_formado", "Un punto del gráfico no trae su x y su y."
            )
        extras = {
            clave: _json_de_banco(valor)
            for clave, valor in punto.items()
            if clave not in ("x", "y", "serie")
        }
        serie = punto.get("serie")
        if serie is not None and not isinstance(serie, str):
            raise _AvisoAdaptador(
                "resultado_mal_formado", "La serie de un punto del gráfico no es texto."
            )
        puntos_json.append(
            {
                "x": _json_de_banco(punto["x"]),
                "y": _json_de_banco(punto["y"]),
                "serie": serie,
                "extras": extras,
            }
        )
    if tipo in ("tarta", "rosquilla"):
        categorias = {(type(punto["x"]).__name__, punto["x"]) for punto in puntos_json}
        porciones_validas = (
            all(
                isinstance(punto["y"], int | float)
                and not isinstance(punto["y"], bool)
                and punto["y"] >= 0
                for punto in puntos_json
            )
            and sum(
                float(punto["y"]) for punto in puntos_json if isinstance(punto["y"], int | float)
            )
            > 0
        )
        tipo_contrato = "anillo" if 2 <= len(categorias) <= 6 and porciones_validas else "barras"
    elif tipo in _TIPO_GRAFICO_BANCO_A_CONTRATO:
        tipo_contrato = _TIPO_GRAFICO_BANCO_A_CONTRATO[tipo]
    else:
        raise _AvisoAdaptador(
            "no_encaja",
            f"El gráfico «{tipo}» no está en el catálogo cerrado del dashboard "
            "(línea, barras, barras apiladas, anillo de dos a seis categorías, "
            "dispersión, mapa y mapa de calor; fuera tarta con muchas "
            "porciones, 3D y doble eje), así que no se pinta inventado. "
            "El resto del dashboard sigue igual.",
        )
    if tipo == "piramide":
        for punto in puntos_json:
            # «y» lleva el signo del lado izquierdo solo para dibujar;
            # en barras va el valor real y el grupo como serie.
            if isinstance(punto["extras"].get("valor"), int | float):
                punto["y"] = punto["extras"]["valor"]
            elif isinstance(punto["y"], int | float):
                punto["y"] = abs(punto["y"])
            if punto["serie"] is None and isinstance(punto["extras"].get("grupo"), str):
                punto["serie"] = punto["extras"]["grupo"]
    extras_grafico = {
        clave: _json_de_banco(valor)
        for clave, valor in grafico.items()
        if clave not in ("tipo", "columna_x", "columna_y", "columna_grupo", "puntos")
    }
    avisos_traduccion: list[str] = []
    if tipo_contrato != tipo:
        extras_grafico["tipo_banco"] = tipo
        avisos_traduccion.append(
            f"En el dashboard este gráfico se enseña como «{tipo_contrato}» "
            f"(catálogo cerrado de gráficos); el tipo original «{tipo}» y sus "
            "cifras completas quedan en los extras y en la tabla exacta."
        )
    datos: dict[str, Any] = {
        "avisos": avisos_traduccion,
        "tipo_grafico": tipo_contrato,
        "columna_x": grafico.get("columna_x"),
        "columna_y": grafico.get("columna_y"),
        "columna_grupo": grafico.get("columna_grupo"),
        "puntos": puntos_json,
        "extras": extras_grafico,
        "tabla_exacta": None,
    }
    for clave in ("columna_x", "columna_y", "columna_grupo"):
        if datos[clave] is not None and not isinstance(datos[clave], str):
            raise _AvisoAdaptador("resultado_mal_formado", f"La «{clave}» del gráfico no es texto.")
    if resultado.get("tabla") is not None:
        datos["tabla_exacta"] = _tabla_de(resultado, exigir_filas=True)
    return datos


def _construir_piezas(
    entrada: dict, resultado: dict, id: str, titulo: str, posicion: Any, opciones: dict
) -> list[dict[str, Any]]:
    clase = entrada["clase_resultado"]
    tipo_pieza = entrada["pieza"]
    procedencia = _procedencia(resultado)
    if tipo_pieza == "comparar_grupos":
        tabla = _tabla_de(resultado, exigir_filas=True)
        cifra = procedencia["cifra"] or {}
        diferencia = cifra.get("diferencia")
        if isinstance(diferencia, bool) or not isinstance(diferencia, int | float):
            raise _AvisoAdaptador(
                "sin_datos",
                "La comparación todavía no tiene diferencia calculada que enseñar.",
            )
        if len(tabla["filas"]) < 2 or len(tabla["columnas"]) < 2:
            raise _AvisoAdaptador(
                "resultado_mal_formado",
                "La tabla de la comparación no trae los dos grupos con su media.",
            )
        columna_grupo = tabla["columnas"][0]["nombre"]
        columna_media = tabla["columnas"][1]["nombre"]
        fila_a, fila_b = tabla["filas"][0], tabla["filas"][1]
        grupo_a, grupo_b = fila_a[columna_grupo], fila_b[columna_grupo]
        media_a, media_b = fila_a[columna_media], fila_b[columna_media]
        for media in (media_a, media_b):
            if isinstance(media, bool) or not isinstance(media, int | float):
                raise _AvisoAdaptador(
                    "resultado_mal_formado", "La media de un grupo comparado no es un número."
                )
        if not _cerca(float(media_b) - float(media_a), diferencia):
            raise _AvisoAdaptador(
                "resultado_mal_formado",
                "La diferencia de la comparación no cuadra con las medias de su tabla.",
            )
        posicion_tabla = posicion or dict(_POSICION_DEFECTO["tabla"])
        # Indicador a la derecha de la tabla; si no cabe en la rejilla,
        # debajo. Quien pinte el lienzo puede recolocar ambas.
        if posicion_tabla["x"] + posicion_tabla["ancho"] + 3 <= 10_000:
            posicion_indicador = {
                "x": posicion_tabla["x"] + posicion_tabla["ancho"],
                "y": posicion_tabla["y"],
                "ancho": 3,
                "alto": 2,
            }
        else:
            posicion_indicador = {
                "x": posicion_tabla["x"],
                "y": posicion_tabla["y"] + posicion_tabla["alto"],
                "ancho": 3,
                "alto": 2,
            }
        pieza_tabla = _pieza(
            "tabla",
            f"{id}:tabla",
            titulo,
            {**tabla, **procedencia},
            posicion_tabla,
            opciones,
        )
        indicador = producir_indicador(
            f"{id}:indicador",
            f"{titulo} · media",
            media_b,
            etiqueta=f"media de {grupo_b}",
            valor_anterior=media_a,
            etiqueta_comparacion=f"frente a {grupo_a}",
            posicion=posicion_indicador,
            opciones=opciones,
        )
        indicador["datos"].update(procedencia)
        return [pieza_tabla, validar_pieza(indicador)]
    if tipo_pieza == "arbol_decision":
        # Reglas en cascada (texto) y tabla por fila con predicción y
        # probabilidad: las dos, como en la previa del banco. Un
        # resultado viejo sin texto enseña solo su tabla, declarado
        # en los avisos, sin inventar reglas.
        tabla = _tabla_de(resultado, exigir_filas=True)
        texto = resultado.get("texto")
        posicion_texto = posicion or dict(_POSICION_DEFECTO["texto"])
        posicion_tabla = {
            **posicion_texto,
            "y": posicion_texto["y"] + posicion_texto["alto"],
        }
        pieza_tabla = _pieza(
            "tabla",
            f"{id}:tabla" if isinstance(texto, str) and texto.strip() else id,
            titulo,
            {**tabla, **procedencia},
            posicion_tabla if isinstance(texto, str) and texto.strip() else posicion,
            opciones,
        )
        if not (isinstance(texto, str) and texto.strip()):
            pieza_tabla["datos"]["avisos"] = [
                "Este resultado no trae las reglas del árbol (es de una "
                "versión anterior): vuelve a ejecutar la pieza en el "
                "banco R para verlas en cascada con su probabilidad.",
                *pieza_tabla["datos"]["avisos"],
            ]
            return [validar_pieza(pieza_tabla)]
        pieza_texto = _pieza(
            "texto",
            f"{id}:reglas",
            f"{titulo} · reglas",
            {"texto": texto, "aviso": False, "motivo": None, "nivel": None,
             **procedencia},
            posicion_texto,
            opciones,
        )
        return [pieza_texto, pieza_tabla]
    if clase == "tabla":
        datos = {**_tabla_de(resultado, exigir_filas=True), **procedencia}
        if tipo_pieza == "mi_codigo_r":
            aviso_propio = (
                "Paso avanzado · Mi código R: resultado de tu código propio, "
                "con la tabla validada antes de enseñarla."
            )
            if not any("Mi código R" in aviso for aviso in datos["avisos"]):
                datos["avisos"] = [aviso_propio, *datos["avisos"]]
            opciones = {**opciones, "codigo_propio": True}
        return [_pieza("tabla", id, titulo, datos, posicion, opciones)]
    if clase == "grafico":
        grafico = _grafico_de(resultado)
        datos = {**grafico, **procedencia}
        datos["avisos"] = [*grafico["avisos"], *procedencia["avisos"]]
        return [_pieza("grafico", id, titulo, datos, posicion, opciones)]
    if clase == "texto":
        texto = resultado.get("texto")
        if not isinstance(texto, str) or not texto.strip():
            raise _AvisoAdaptador(
                "sin_datos", "Este texto está vacío: escribe el texto y sus huecos."
            )
        datos = {"texto": texto, "aviso": False, "motivo": None, "nivel": None, **procedencia}
        return [_pieza("texto", id, titulo, datos, posicion, opciones)]
    raise _AvisoAdaptador(
        "no_encaja",
        f"La clase de resultado «{clase}» no encaja en el dashboard sin adaptador.",
    )


def adaptar_resultado_banco(
    tipo_pieza: str,
    resultado: Any,
    *,
    id: str,
    titulo: str | None = None,
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Adapta el resultado de una pieza del banco a piezas del contrato.

    Devuelve una lista: una pieza en el caso directo y en
    ``mi_codigo_r``; dos en ``comparar_grupos`` (tabla de medias e
    indicador con la media del segundo grupo comparada con la del
    primero, ids ``<id>:tabla`` y ``<id>:indicador``); y una pieza
    aviso en su hueco cuando no hay nada presentable que enseñar
    (comodín que no encaja, ``espera_r``/``error`` sin datos, tabla
    sin filas, gráfico sin puntos, resultado mal formado…). Si el
    resultado trae datos descriptivos marcados ``sin_contraste_r`` se
    adapta con ese aviso dentro, como en ``aptitud_dashboard``.

    Args:
        tipo_pieza: id del catálogo del banco (p. ej. ``descriptivos``).
        resultado: dict de resultado del banco, o ``None``.
        id: identificador de la pieza en el dashboard.
        titulo: título visible; por defecto el del catálogo.
        posicion: hueco en la rejilla; por defecto según el tipo.
        opciones: opciones del lienzo; el adaptador añade ``origen``.

    Raises:
        ValueError: si ``tipo_pieza`` no está en el catálogo o el id,
            el título, la posición o las opciones no valen. El
            contenido del resultado nunca lanza: sale como aviso.
    """
    entrada = _POR_PIEZA_BANCO.get(tipo_pieza) if isinstance(tipo_pieza, str) else None
    if entrada is None:
        raise ValueError(f"«{tipo_pieza}» no es una pieza del catálogo del banco.")
    titulo = titulo if titulo is not None else entrada["titulo"]
    # Los argumentos de quien llama se validan antes: un error ahí es
    # de programación, no un aviso en el hueco.
    pieza_aviso(id, titulo, "comprobación", posicion=posicion, opciones=opciones)
    opciones_finales = {
        **(opciones or {}),
        "origen": {"banco_pieza": tipo_pieza, "clase_resultado": entrada["clase_resultado"]},
    }
    posicion_aviso = posicion or dict(
        _POSICION_DEFECTO[entrada["tipos_contrato"][0]]
        if entrada["tipos_contrato"]
        else _POSICION_DEFECTO["texto"]
    )

    def aviso(motivo: str, texto: str, nivel: str = "ambar") -> list[dict[str, Any]]:
        return [
            pieza_aviso(
                id,
                titulo,
                texto[:2_000],
                motivo=motivo,
                nivel=nivel,
                posicion=posicion_aviso,
                opciones=opciones_finales,
            )
        ]

    if entrada["encaje"] == "no_encaja":
        return aviso(
            "no_encaja",
            f"«{entrada['titulo']}» no encaja todavía en el dashboard: es un "
            "comodín declarado que no se ejecuta como pieza guiada y va por "
            "«Mi código R». No se inventa ningún resultado para este hueco.",
        )
    if not isinstance(resultado, dict):
        return aviso(
            "sin_resultado",
            "Esta pieza todavía no tiene resultado que enseñar en el dashboard.",
        )
    estado = resultado.get("estado")
    if estado in ("comodin_declarado", "no_disponible_hasta_fijar"):
        textos = _textos_de(resultado, "avisos") if isinstance(resultado, dict) else []
        return aviso(
            str(estado),
            " ".join(textos)
            or f"«{entrada['titulo']}» no está disponible todavía para el dashboard.",
        )
    error = resultado.get("error")
    error = error if isinstance(error, str) and error.strip() else None
    espera_r = resultado.get("espera_r") is True or estado == "espera_r"
    sin_contraste = resultado.get("sin_contraste_r") is True
    try:
        piezas = _construir_piezas(entrada, resultado, id, titulo, posicion, opciones_finales)
    except _AvisoAdaptador as fallo:
        if espera_r:
            textos = []
            try:
                textos = _textos_de(resultado, "avisos")
            except _AvisoAdaptador:
                textos = []
            return aviso(
                "espera_r",
                error
                or " ".join(textos)
                or "En espera: falta R para calcular esta pieza; el resto del "
                "dashboard sigue igual y no se inventa ninguna cifra.",
            )
        if error:
            return aviso("error", error, nivel="rojo")
        return aviso(fallo.motivo, fallo.texto, nivel=fallo.nivel)
    except Exception as fallo:  # el contenido del resultado nunca tumba el lote
        if error:
            return aviso("error", error, nivel="rojo")
        return aviso(
            "resultado_mal_formado",
            "El resultado de esta pieza no encaja en el dashboard tal cual "
            f"viene ({type(fallo).__name__}: {str(fallo)[:400]}). "
            "El resto sigue igual.",
            nivel="rojo",
        )
    if (error or espera_r) and not sin_contraste:
        if espera_r:
            return aviso(
                "espera_r",
                error
                or "En espera: falta R para calcular esta pieza; el resto del "
                "dashboard sigue igual y no se inventa ninguna cifra.",
            )
        return aviso("error", error or "Esta pieza tiene un error.", nivel="rojo")
    if sin_contraste:
        aviso_sin_contraste = error or (
            "Sin contraste de R: se enseñan los datos ya comprobados en "
            "Python, marcados sin contraste; el intervalo y el valor p no "
            "se inventan."
        )
        for pieza in piezas:
            if aviso_sin_contraste not in pieza["datos"]["avisos"]:
                pieza["datos"]["avisos"] = [aviso_sin_contraste, *pieza["datos"]["avisos"]]
            pieza["opciones"] = {**pieza["opciones"], "sin_contraste_r": True}
        piezas = [validar_pieza(pieza) for pieza in piezas]
    return piezas


def adaptar_lote_banco(entradas: Any) -> list[dict[str, Any]]:
    """Adapta un lote de resultados del banco sin que uno tumbe el resto.

    Cada entrada es ``{pieza, resultado, id, titulo?, posicion?,
    opciones?}``. Una entrada mal formada sale como pieza aviso en su
    hueco y el lote final pasa por ``validar_lote`` (ids repetidos
    incluidos).
    """
    if not isinstance(entradas, list):
        raise TypeError(f"«entradas» debe ser una lista; se ha recibido {type(entradas).__name__}.")
    piezas: list[dict[str, Any]] = []
    for indice, entrada in enumerate(entradas):
        try:
            if not isinstance(entrada, dict):
                raise ValueError("cada entrada del lote es un objeto")
            piezas.extend(
                adaptar_resultado_banco(
                    entrada.get("pieza"),
                    entrada.get("resultado"),
                    id=entrada.get("id") or f"pieza-{indice + 1}",
                    titulo=entrada.get("titulo"),
                    posicion=entrada.get("posicion"),
                    opciones=entrada.get("opciones"),
                )
            )
        except Exception as error:
            id_crudo = entrada.get("id") if isinstance(entrada, dict) else None
            piezas.append(
                pieza_aviso(
                    id_crudo
                    if isinstance(id_crudo, str) and id_crudo.strip()
                    else f"pieza-{indice + 1}",
                    "Pieza sin título",
                    "Esta entrada no se puede adaptar al dashboard tal cual "
                    f"viene: {str(error)[:400]} El resto sigue igual.",
                    motivo="pieza_mal_formada",
                    nivel="rojo",
                    posicion=_posicion_de(entrada, indice),
                )
            )
    return validar_lote(piezas)
