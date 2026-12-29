"""Resúmenes en llano: cadencia, estado de datos y cifras.

Textos cortos que dicen cómo están los datos (frescura,
cadencia propuesta, resumen de un gráfico) sin jerga y sin
inventar cifras que no salgan del resultado guardado.
"""

import math
from datetime import datetime
from typing import Any

from etlmaster.banco_r import banco as banco_mod
from etlmaster.dominio.dominio import Carga, Fuente

from .comun import _plural

# Cadencia declarada por fuente, «espero datos nuevos
# cada N días» (día=1, semana=7, mes=30 declarados, o N 1-365). Es
# negocio como datos guardado en detalle (sin migración); sin
# declaración no hay «tarde» y nunca se infiere en silencio.
CADENCIA_DIAS_MIN = 1

CADENCIA_DIAS_MAX = 365


def _cadencia_dias_valida(valor: Any) -> int | None:
    """Cadencia en días si es un entero 1-365; si no, ``None``.

    Un valor corrupto en ``detalle`` se trata como sin cadencia:
    nunca como un «tarde» inventado.
    """
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    if CADENCIA_DIAS_MIN <= valor <= CADENCIA_DIAS_MAX:
        return valor
    return None


def _cadencia_dias_fuente(fuente: Fuente) -> int | None:
    """Cadencia declarada de la fuente, o ``None`` sin declarar."""
    if fuente.origen == "foto":
        return None
    return _cadencia_dias_valida((fuente.detalle or {}).get("cadencia_dias"))


def _cadencia_propuesta(cargas: list[Carga]) -> tuple[int, int] | None:
    """Propuesta de cadencia desde el historial, sin aplicarla.

    Mediana de los intervalos entre cargas (orden de llegada) en
    días, acotada 1-365. Solo con al menos 3 cargas y 2 intervalos
    positivos: con menos no hay patrón que proponer sin fingir. La
    persona la confirma en el detalle o elige otra.

    Returns:
        ``(dias_propuestos, num_cargas)`` o ``None`` sin propuesta.
    """
    if len(cargas) < 3:
        return None
    intervalos = sorted(
        (siguiente.fecha - anterior.fecha).total_seconds() / 86400
        for anterior, siguiente in zip(cargas, cargas[1:], strict=False)
        if siguiente.fecha > anterior.fecha
    )
    if len(intervalos) < 2:
        return None
    mitad = len(intervalos) // 2
    mediana = (
        intervalos[mitad]
        if len(intervalos) % 2
        else (intervalos[mitad - 1] + intervalos[mitad]) / 2
    )
    dias = max(CADENCIA_DIAS_MIN, min(CADENCIA_DIAS_MAX, round(mediana)))
    return dias, len(cargas)


def _valor_de_archivo(valor: Any) -> Any:
    """Recupera un valor leído de un archivo .etlmaster.

    Args:
        valor: valor tal cual viene del JSON importado.

    Returns:
        El valor con los flotantes no finitos marcados vueltos a número.
    """
    if isinstance(valor, dict):
        if set(valor) == {"__numero_no_finito__"}:
            try:
                return float(valor["__numero_no_finito__"])
            except (TypeError, ValueError):
                return valor
        return {clave: _valor_de_archivo(dato) for clave, dato in valor.items()}
    if isinstance(valor, list):
        return [_valor_de_archivo(dato) for dato in valor]
    return valor


def _valor_para_archivo(valor: Any) -> Any:
    """Prepara una fila en bruto para el JSON del archivo .etlmaster.

    Las filas viajan tal cual llegaron (llegada en bruto): no se quita
    ninguna columna aunque se llame «token»; solo se marcan los
    flotantes no finitos para que el JSON sea estricto.

    Args:
        valor: fila o valor de celda tal cual está guardado.

    Returns:
        Copia JSON-estricta del valor.
    """
    if isinstance(valor, dict):
        return {clave: _valor_para_archivo(dato) for clave, dato in valor.items()}
    if isinstance(valor, list | tuple):
        return [_valor_para_archivo(dato) for dato in valor]
    if isinstance(valor, float) and not math.isfinite(valor):
        return {"__numero_no_finito__": str(valor)}
    return valor


def _estado_datos(
    codigo: str = "actual",
    *,
    ejecutado_en: datetime | None = None,
    motivo: str = "",
    etiqueta: str | None = None,
) -> dict:
    """Estado de vigencia de los datos que enseña el panel.

    Args:
        codigo: actual, muestra, cambios_sin_ejecutar, sin_ejecutar,
            error o ejecutando.
        ejecutado_en: cuándo se produjo el resultado guardado que se
            está enseñando, si lo hay.
        motivo: explicación llana de por qué quedó antiguo o falló.

    Returns:
        Dict {codigo, etiqueta, ejecutado_en, cambios_sin_ejecutar,
        motivo}; la etiqueta lleva icono y texto, nunca solo color.
    """
    etiquetas = {
        "actual": "✓ Ejecutado y al día",
        "muestra": "◐ Muestra para preparar",
        "cambios_sin_ejecutar": "⚠ Cambios sin ejecutar",
        "sin_ejecutar": "○ Sin ejecutar todavía",
        "error": "✕ Error en la última ejecución",
        "ejecutando": "◐ Ejecutando…",
        "parcial": "◐ Parcial: no se completó para todos los valores",
        "informe_roto": "✕ Informe roto",
        "error_calculo": "✕ No se ha calculado",
        "sin_origen": "✕ Sin origen: la pieza ya no está en el banco",
        "desactualizada": "⚠ Desactualizada: vuelve a ejecutar la pieza",
        "sin_configurar": "○ Sin configurar",
    }
    return {
        "codigo": codigo,
        "etiqueta": etiqueta or etiquetas.get(codigo, etiquetas["actual"]),
        "ejecutado_en": ejecutado_en.isoformat() if ejecutado_en else None,
        "cambios_sin_ejecutar": codigo == "cambios_sin_ejecutar",
        "motivo": motivo,
    }

_MESES_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _nombre_comprensible(nombre: str) -> str:
    """Nombre de salida o pieza en llano para enseñar.

    «ventas_limpias» se enseña «ventas limpias»: la procedencia de una
    tarjeta o de un PDF no lleva nombres técnicos con guiones bajos.
    Solo es presentación; el nombre guardado no cambia.

    Args:
        nombre: nombre guardado de la salida o de la pieza.

    Returns:
        El mismo nombre con guiones bajos como espacios.
    """
    limpio = " ".join(str(nombre or "").replace("_", " ").split())
    return limpio or str(nombre or "")


def _resumen_textual_pares(
    pares: list[tuple[str, Any]], entero: bool = False
) -> str:
    """Resumen en palabras de un gráfico, con sus cifras exactas.

    «Online 38 · Tienda 31»: las mismas cifras de la tabla exacta, en
    una frase que se puede leer, copiar o escuchar. Si hay muchos
    grupos se enseñan los doce primeros y cuántos quedan en la tabla,
    para que el resumen nunca parezca el total.

    Args:
        pares: lista de (etiqueta, valor) en el orden del gráfico.
        entero: sin corte de doce, para el resumen solo-lector del
            Dashboard, que el lector de pantalla lee entero.

    Returns:
        Frase con etiqueta y valor por grupo, o cadena vacía.
    """
    if not pares:
        return ""
    visibles = pares if entero else pares[:12]
    partes = [
        f"{etiqueta} "
        + (
            "— (sin valor)"
            if valor is None
            else banco_mod.formatear_numero_es(valor)
            if isinstance(valor, int | float) and not isinstance(valor, bool)
            else str(valor)
        )
        for etiqueta, valor in visibles
    ]
    if len(pares) > len(visibles):
        partes.append(f"y {len(pares) - len(visibles)} grupos más en la tabla exacta")
    return " · ".join(partes)


def _pares_resumen_grafico_banco(grafico: dict) -> list[tuple[str, Any]]:
    """Pares (etiqueta, valor) del resumen textual según el tipo.

    El par genérico (x, y) engaña en los tipos nuevos: en la
    pirámide la y del grupo izquierdo va con signo solo para
    dibujar, en el mapa de calor la y es el grupo y el número va en
    «valor», en apiladas/agrupadas falta la serie y en la curva ROC
    los puntos son fracciones sin etiqueta. Cada tipo resume con
    sus datos preparados, sin recalcular nada.

    Args:
        grafico: gráfico del banco tal como lo prepara la pieza.

    Returns:
        Pares en el orden del gráfico, listos para
        ``_resumen_textual_pares``.
    """
    tipo = str(grafico.get("tipo") or "")
    puntos = grafico.get("puntos") or []
    numero = banco_mod.formatear_numero_es
    if tipo in ("tarta", "rosquilla"):
        return [
            (f"{punto.get('x')} ({numero(punto.get('porcentaje'))} %)", punto.get("y"))
            for punto in puntos
        ]
    if tipo == "piramide":
        en_porcentaje = grafico.get("en") == "porcentaje"
        return [
            (
                f"{punto.get('x')} · {punto.get('grupo')}"
                + (f" ({numero(punto.get('porcentaje'))} %)" if en_porcentaje else ""),
                punto.get("valor"),
            )
            for punto in puntos
        ]
    if tipo == "mapa_calor":
        return [
            (f"{celda.get('x')} · {celda.get('y')}", celda.get("valor"))
            for celda in (grafico.get("celdas") or puntos)
        ]
    if tipo in ("barras_apiladas", "barras_agrupadas"):
        return [(f"{punto.get('x')} · {punto.get('serie')}", punto.get("y")) for punto in puntos]
    if tipo == "embudo":
        return [
            (
                f"{punto.get('x')} ({numero(punto.get('porcentaje_del_primero'))} %"
                " del primer paso)",
                punto.get("y"),
            )
            for punto in puntos
        ]
    if tipo == "cascada":
        return [
            (
                f"{punto.get('x')} (acumulado {numero(punto.get('acumulado'))})",
                punto.get("y"),
            )
            for punto in puntos
        ]
    if tipo == "violin":
        violines = grafico.get("violines") or []
        if violines:
            return [
                (f"{violin.get('grupo')} (mediana)", violin.get("mediana")) for violin in violines
            ]
    if tipo == "curva_roc":
        pares_roc: list[tuple[str, Any]] = []
        if grafico.get("auc") is not None:
            pares_roc.append(("AUC", grafico.get("auc")))
        if grafico.get("umbral") is not None:
            pares_roc.append(("umbral", grafico.get("umbral")))
        return pares_roc
    return [(str(punto.get("x")), punto.get("y")) for punto in puntos]


def _variacion_texto(actual: float, anterior: float) -> str:
    """Variación frente a la cifra anterior, concretando el porcentaje.

    Args:
        actual: cifra de ahora.
        anterior: cifra comparable del mes anterior.

    Returns:
        «+6 %» / «−3,5 %», o la explicación llana si partía de cero
        (sin porcentaje inventado).
    """
    if anterior == 0:
        return "sin porcentaje, porque partía de cero"
    porcentaje = (actual - anterior) / abs(anterior) * 100
    signo = "+" if porcentaje > 0 else "−" if porcentaje < 0 else ""
    texto = banco_mod.formatear_numero_es(round(abs(porcentaje), 1))
    return f"{signo}{texto} %"


def _alcance_completa() -> dict:
    """Alcance de una ejecución completa, en la forma del contrato.

    Returns:
        Dict {tipo, nodo_id, nodo_nombre, etiqueta} de la ejecución
        completa; también es lo que se expone para ejecuciones antiguas
        guardadas sin alcance.
    """
    return {
        "tipo": "completa",
        "nodo_id": None,
        "nodo_nombre": None,
        "etiqueta": "Ejecución completa",
    }


def _alcance_de_resumen(resumen: dict) -> dict:
    """Alcance guardado en el resumen de una ejecución, o la completa.

    Args:
        resumen: resumen guardado de la ejecución.

    Returns:
        El alcance tal cual se guardó; si la ejecución es antigua y no
        lo trae, el alcance completo.
    """
    alcance = resumen.get("alcance")
    if isinstance(alcance, dict) and alcance.get("tipo") in ("completa", "hasta", "desde", "solo"):
        return {
            "tipo": alcance["tipo"],
            "nodo_id": alcance.get("nodo_id"),
            "nodo_nombre": alcance.get("nodo_nombre"),
            "etiqueta": alcance.get("etiqueta") or "Ejecución completa",
        }
    return _alcance_completa()


def _aviso_errores_previos(errores_previos: int) -> str | None:
    """Aviso llano de filas que no han llegado hasta aquí.

    Args:
        errores_previos: filas con valores que no encajan en pasos
            anteriores, que no se ven en este panel.

    Returns:
        El aviso, o ``None`` si no hay ninguna.
    """
    if not errores_previos:
        return None
    return (
        f"Hay {errores_previos} "
        f"{_plural(errores_previos, 'fila', 'filas')} que no "
        f"{_plural(errores_previos, 'ha', 'han')} pasado hasta aquí por "
        "valores que no encajan en el tipo de su columna en pasos "
        "anteriores; este resultado lleva solo las filas buenas. "
        "Corrígelas en «3 · Trabajo»: si esos valores son intencionados, "
        "pon «Cambiar el tipo» a Texto justo después del paso donde se "
        "apartaron y volverán con las buenas."
    )
