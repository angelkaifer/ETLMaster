"""Productores de piezas y mapeo del catálogo del banco.

Indicador, flujo, alerta y filtro se producen aquí desde la receta;
el mapeo dice cómo encaja cada pieza del banco en el Dashboard.
"""

from typing import Any

from .contrato_modelos import (
    _POSICION_DEFECTO,
    VERSION_CONTRATO,
    _nivel_semaforo,
    _numero_finito,
    formatear_valor_indicador,
    formatear_variacion_indicador,
    validar_pieza,
)

# ---------------------------------------------------------------------------
# Productores nuevos en Python: indicador, alerta y filtro
# ---------------------------------------------------------------------------


def _pieza(tipo: str, id: str, titulo: str, datos: dict, posicion: Any, opciones: Any) -> dict:
    return validar_pieza(
        {
            "version": VERSION_CONTRATO,
            "id": id,
            "tipo": tipo,
            "titulo": titulo,
            "posicion": posicion or dict(_POSICION_DEFECTO[tipo]),
            "datos": datos,
            "opciones": opciones or {},
        }
    )


def producir_indicador(
    id: str,
    titulo: str,
    valor: int | float,
    *,
    formato: str = "numero",
    moneda: str | None = None,
    decimales: int | None = None,
    etiqueta: str | None = None,
    valor_anterior: int | float | None,
    etiqueta_comparacion: str | None = None,
    ocultar_comparacion: bool = False,
    umbral_ambar: int | float | None = None,
    umbral_rojo: int | float | None = None,
    direccion_semaforo: str = "mayor_mejor",
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Indicador con comparación y semáforo calculados, no escritos a mano.

    Args:
        id: identificador único de la pieza en el dashboard.
        titulo: título visible.
        valor: cifra actual; en porcentaje, puntos porcentuales.
        formato: ``moneda``, ``numero`` o ``porcentaje``.
        moneda: código de 3 letras con formato moneda.
        decimales: decimales a enseñar; por (1 en porcentaje).
        etiqueta: qué mide el valor, si el título no basta.
        valor_anterior: cifra con la que comparar (periodo anterior
            u objetivo); ``None`` solo cuando no hay anterior, y
            entonces ``etiqueta_comparacion`` declara por qué.
        etiqueta_comparacion: contra qué se compara, en llano.
        ocultar_comparacion: la comparación sigue en los datos pero
            el lienzo no la pinta (``opciones.ocultar_comparacion``).
        umbral_ambar: frontera entre verde y ámbar del semáforo.
        umbral_rojo: frontera entre ámbar y rojo; van los dos o ninguno.
        direccion_semaforo: ``mayor_mejor`` o ``menor_mejor``.
        posicion: hueco en la rejilla; por defecto 3x2 en el origen.
        opciones: opciones del lienzo, JSON.

    Returns:
        Pieza indicador validada del contrato.

    Raises:
        TypeError: si el valor no es un número.
        ValueError: si formato, moneda, decimales o umbrales no valen.
    """
    if valor_anterior is None and not etiqueta_comparacion:
        raise ValueError(
            "sin «valor_anterior» la comparación debe declarar por qué en "
            "«etiqueta_comparacion» (p. ej. «sin periodo anterior con el "
            "que comparar»): no se inventa un anterior."
        )
    if not isinstance(ocultar_comparacion, bool):
        raise ValueError("«ocultar_comparacion» debe ser verdadero o falso.")
    if formato == "moneda" and moneda is None:
        moneda = "EUR"
    if decimales is None:
        decimales = 1 if formato == "porcentaje" else 2
    datos: dict[str, Any] = {
        "avisos": [],
        "supuestos": [],
        "resumen": None,
        "cuentas": None,
        "cifra": None,
        "valor": valor,
        "valor_formateado": formatear_valor_indicador(valor, formato, moneda, decimales),
        "etiqueta": etiqueta,
        "formato": formato,
        "moneda": moneda,
        "decimales": decimales,
        "comparacion": None,
        "semaforo": None,
    }
    if valor_anterior is None:
        datos["comparacion"] = {
            "valor_anterior": None,
            "etiqueta": etiqueta_comparacion,
            "variacion_absoluta": None,
            "variacion_porcentual": None,
            "variacion_formateada": None,
        }
    else:
        _numero_finito(valor_anterior)
        variacion = float(valor) - float(valor_anterior)
        datos["comparacion"] = {
            "valor_anterior": valor_anterior,
            "etiqueta": etiqueta_comparacion,
            "variacion_absoluta": variacion,
            # Solo con anterior positivo: desde cero o un negativo
            # el % engaña; la variación absoluta dice la verdad.
            "variacion_porcentual": (
                None if valor_anterior <= 0 else 100.0 * variacion / float(valor_anterior)
            ),
            "variacion_formateada": formatear_variacion_indicador(
                variacion, formato, moneda, decimales
            ),
        }
    if (umbral_ambar is None) != (umbral_rojo is None):
        raise ValueError("el semáforo lleva umbral ámbar y rojo, o ninguno.")
    if umbral_ambar is not None and umbral_rojo is not None:
        _numero_finito(umbral_ambar)
        _numero_finito(umbral_rojo)
        datos["semaforo"] = {
            "nivel": _nivel_semaforo(valor, umbral_ambar, umbral_rojo, direccion_semaforo),
            "umbral_ambar": umbral_ambar,
            "umbral_rojo": umbral_rojo,
            "direccion": direccion_semaforo,
        }
    opciones_finales = dict(opciones or {})
    if ocultar_comparacion:
        opciones_finales["ocultar_comparacion"] = True
    return _pieza("indicador", id, titulo, datos, posicion, opciones_finales)


def producir_flujo(
    id: str,
    titulo: str,
    columna_origen: str,
    columna_destino: str,
    columna_valor: str,
    bandas: list[dict[str, Any]],
    *,
    formato: str = "numero",
    moneda: str | None = None,
    decimales: int | None = None,
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Mapa de flujo desde bandas {origen, destino, valor} ya sumadas.

    Los nodos nacen de las bandas (su valor es la suma de sus
    bandas, nunca tecleado aparte) y cada cifra va formateada con
    el mismo formato en nodo y banda. Valor negativo o formato
    porcentaje: ``ValueError`` en llano, sin pieza rota.

    Args:
        id: identificador único de la pieza.
        titulo: título visible.
        columna_origen: dimensión de la que sale el flujo.
        columna_destino: dimensión a la que llega.
        columna_valor: medida sumable que llevan las bandas.
        bandas: lista de {origen, destino, valor} con etiquetas.
        formato: ``moneda`` o ``numero`` (porcentaje no se suma).
        moneda: código de 3 letras con formato moneda (EUR).
        decimales: por en moneda y 0 en conteo entero.
        posicion: hueco en la rejilla; por defecto 6x4.
        opciones: opciones del lienzo, JSON.

    Returns:
        Pieza flujo validada del contrato.
    """
    if formato == "porcentaje":
        raise ValueError(
            "un mapa de flujo suma una medida: un porcentaje no se suma "
            "entre bandas; elige una cifra sumable o una tabla.")
    if formato == "moneda" and moneda is None:
        moneda = "EUR"
    if decimales is None:
        decimales = 2 if formato == "moneda" else 0
    sumas_origen: dict[str, float] = {}
    sumas_destino: dict[str, float] = {}
    bandas_limpias = []
    for banda in bandas or []:
        if not isinstance(banda, dict):
            raise ValueError("cada banda del mapa de flujo es un objeto {origen, destino, valor}.")
        origen = str(banda.get("origen") or "").strip()
        destino = str(banda.get("destino") or "").strip()
        valor = banda.get("valor")
        if not origen or not destino:
            raise ValueError("cada banda del mapa de flujo dice de qué nodo sale y a cuál llega.")
        _numero_finito(valor)
        if valor < 0:
            raise ValueError(
                f"la banda de «{origen}» a «{destino}» lleva un valor "
                f"negativo ({valor}): el mapa de flujo no lo pinta; "
                "revisa el resultado o míralo en tabla.")
        sumas_origen[origen] = sumas_origen.get(origen, 0.0) + float(valor)
        sumas_destino[destino] = sumas_destino.get(destino, 0.0) + float(valor)
        bandas_limpias.append({
            "origen": f"origen:{origen}",
            "destino": f"destino:{destino}",
            "valor": valor,
            "valor_formateado": formatear_valor_indicador(
                valor, formato, moneda, decimales),
        })
    if not bandas_limpias:
        raise ValueError("el mapa de flujo necesita al menos una banda con su cifra.")
    nodos = [
        {"id": f"origen:{etiqueta}", "etiqueta": etiqueta, "lado": "origen",
         "valor": valor,
         "valor_formateado": formatear_valor_indicador(
             valor, formato, moneda, decimales)}
        for etiqueta, valor in sorted(
            sumas_origen.items(), key=lambda par: -par[1])
    ] + [
        {"id": f"destino:{etiqueta}", "etiqueta": etiqueta, "lado": "destino",
         "valor": valor,
         "valor_formateado": formatear_valor_indicador(
             valor, formato, moneda, decimales)}
        for etiqueta, valor in sorted(
            sumas_destino.items(), key=lambda par: -par[1])
    ]
    datos = {
        "avisos": [], "supuestos": [], "resumen": None, "cuentas": None,
        "cifra": None,
        "columna_origen": columna_origen,
        "columna_destino": columna_destino,
        "columna_valor": columna_valor,
        "formato": formato, "moneda": moneda, "decimales": decimales,
        "nodos": nodos, "bandas": bandas_limpias,
    }
    return _pieza("flujo", id, titulo, datos, posicion, opciones)


def producir_alerta(
    id: str,
    titulo: str,
    nivel: str,
    mensaje: str,
    *,
    detalle: str | None = None,
    valor: int | float | None = None,
    umbral: int | float | None = None,
    comparador_umbral: str = "mayor_igual",
    descripcion_umbral: str | None = None,
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Alerta de negocio: nivel verde/ámbar/rojo, mensaje y umbral.

    Si van ``valor`` y ``umbral``, el nivel debe cuadrar con si el
    valor cruza el umbral (cruzado: ámbar o rojo; sin cruzar: verde);
    la gravedad entre ámbar y rojo la decide quien produce.
    """
    datos: dict[str, Any] = {
        "avisos": [],
        "nivel": nivel,
        "mensaje": mensaje,
        "detalle": detalle,
        "valor": valor,
        "umbral": None,
    }
    if umbral is not None:
        _numero_finito(umbral)
        datos["umbral"] = {
            "valor": umbral,
            "comparador": comparador_umbral,
            "descripcion": descripcion_umbral,
        }
    elif descripcion_umbral is not None:
        raise ValueError("«descripcion_umbral» sin «umbral» no describe nada.")
    if valor is not None:
        _numero_finito(valor)
    return _pieza("alerta", id, titulo, datos, posicion, opciones)


def producir_filtro(
    id: str,
    titulo: str,
    tipo_filtro: str,
    opciones_filtro: list[dict[str, Any]] | tuple[dict[str, Any], ...] = (),
    *,
    seleccion: Any = None,
    minimo: int | float | None = None,
    maximo: int | float | None = None,
    paso: int | float | None = None,
    afectadas: list[str] | tuple[str, ...] = (),
    posicion: dict[str, Any] | None = None,
    opciones: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Filtro de periodo, categoría o rango, con sus piezas afectadas.

    - ``periodo``: opciones ``{valor: "2026-01", etiqueta: "enero"}``;
      selección un valor o ``None`` (sin filtrar).
    - ``categoria``: opciones de texto o entero; selección lista de
      valores o ``None`` (todas). La lista vacía no vale.
    - ``rango``: sin opciones; ``minimo``/``maximo`` (y ``paso``
      opcional) y selección ``{desde, hasta}`` o ``None``.

    ``afectadas`` son los ids de las piezas que este filtro recalcula;
    el filtro no puede afectarse a sí mismo.
    """
    if tipo_filtro not in ("periodo", "categoria", "rango"):
        raise ValueError(f"«tipo_filtro» debe ser periodo, categoria o rango; no «{tipo_filtro}».")
    datos: dict[str, Any] = {
        "avisos": [],
        "tipo_filtro": tipo_filtro,
        "opciones": [dict(opcion) for opcion in opciones_filtro],
        "seleccion": seleccion,
        "limites": None,
        "afectadas": list(afectadas),
    }
    if tipo_filtro == "rango":
        if minimo is None or maximo is None:
            raise ValueError("un filtro de rango lleva «minimo» y «maximo».")
        datos["limites"] = {"minimo": minimo, "maximo": maximo, "paso": paso}
        datos["constante"] = minimo == maximo
    elif minimo is not None or maximo is not None or paso is not None:
        raise ValueError("«minimo»/«maximo»/«paso» solo valen en un filtro de rango.")
    return _pieza("filtro", id, titulo, datos, posicion, opciones)


# Mapeo completo del catálogo del banco (48 piezas) como datos:
# 43 directos + 2 con adaptador + 3 que no encajan = 48.
# «Filtrar» salió del catálogo R: es oficio de Trabajo.
# Un test lo cruza con el catálogo real para que no se desvíe.
MAPEO_CATALOGO_BANCO: tuple[dict[str, Any], ...] = (
    {
        "pieza": "elegir_tabla",
        "titulo": "Elegir tabla",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "agrupar_resumir",
        "titulo": "Agrupar y resumir con cálculo",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "descriptivos",
        "titulo": "Resumir una columna",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "frecuencias",
        "titulo": "Contar valores y proporciones",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "palabras_repetidas",
        "titulo": "Contar palabras repetidas",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_binomial",
        "titulo": "Contrastar una proporción con lo esperado",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_intervalo_proporcion",
        "titulo": "Calcular el intervalo de una proporción",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "comparar_grupos",
        "titulo": "Comparar grupos",
        "clase_resultado": "comparacion",
        "encaje": "adaptador",
        "tipos_contrato": ("tabla", "indicador"),
    },
    {
        "pieza": "variante_anova",
        "titulo": "Comparar más de dos grupos (ANOVA)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_pareadas",
        "titulo": "Comparar antes y después",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_una_muestra",
        "titulo": "Comparar contra una referencia",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_tost",
        "titulo": "Comprobar equivalencia entre grupos (TOST)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_ancova",
        "titulo": "Comparar grupos teniendo en cuenta otra columna (ANCOVA)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_manova",
        "titulo": "Comparar varias medidas a la vez (MANOVA)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_mcnemar",
        "titulo": "Comparar proporción antes y después (McNemar)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_potencia",
        "titulo": "Calcular el tamaño de muestra necesario",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "contingencia",
        "titulo": "Cruzar dos categorías y contrastar su asociación",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_ab",
        "titulo": "Comparar conversión A/B",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "correlacion",
        "titulo": "Medir la relación entre dos columnas",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "regresion",
        "titulo": "Explicar una columna con otras (regresión lineal)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "curva_roc",
        "titulo": "Medir el acierto de una puntuación (curva ROC)",
        "clase_resultado": "grafico",
        "encaje": "directo",
        "tipos_contrato": ("grafico",),
    },
    {
        "pieza": "mediacion",
        "titulo": "Medir el efecto a través de otra columna (mediación)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_logistica",
        "titulo": "Estimar la probabilidad de sí o no (logística)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_poisson",
        "titulo": "Explicar conteos y tasas (Poisson)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_moderacion",
        "titulo": "Medir si una relación depende de otra columna (moderación)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "serie_temporal",
        "titulo": "Prever una serie en el tiempo",
        "clase_resultado": "grafico",
        "encaje": "directo",
        "tipos_contrato": ("grafico",),
    },
    {
        "pieza": "variante_arima",
        "titulo": "Prever una serie (ARIMA)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "grafico_investigacion",
        "titulo": "Dibujar un gráfico de diagnóstico",
        "clase_resultado": "grafico",
        "encaje": "directo",
        "tipos_contrato": ("grafico",),
    },
    {
        "pieza": "mi_codigo_r",
        "titulo": "Mi código R",
        "clase_resultado": "tabla",
        "encaje": "adaptador",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "comodin_factorial",
        "titulo": "Resumir ítems en factores (análisis factorial)",
        "clase_resultado": "tabla",
        "encaje": "no_encaja",
        "tipos_contrato": (),
    },
    {
        "pieza": "comodin_bayes",
        "titulo": "Contrastar con factor de Bayes",
        "clase_resultado": "tabla",
        "encaje": "no_encaja",
        "tipos_contrato": (),
    },
    {
        "pieza": "comodin_mapa",
        "titulo": "Dibujar un mapa por zona",
        "clase_resultado": "tabla",
        "encaje": "no_encaja",
        "tipos_contrato": (),
    },
    {
        "pieza": "grafico",
        "titulo": "Dibujar un gráfico",
        "clase_resultado": "grafico",
        "encaje": "directo",
        "tipos_contrato": ("grafico",),
    },
    {
        "pieza": "texto_huecos",
        "titulo": "Escribir texto con cifras",
        "clase_resultado": "texto",
        "encaje": "directo",
        "tipos_contrato": ("texto",),
    },
    {
        "pieza": "mixtos",
        "titulo": "Comparar grupos dentro de grupos (mixtos)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "clustering",
        "titulo": "Segmentar filas parecidas",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "agrupar_densidad",
        "titulo": "Agrupar por densidad (DBSCAN)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "arbol_decision",
        "titulo": "Predecir con reglas sí/no (árbol de decisión)",
        "clase_resultado": "reglas_y_tabla",
        "encaje": "adaptador",
        "tipos_contrato": ("texto", "tabla"),
    },
    {
        "pieza": "variante_random_forest",
        "titulo": "Predecir con bosque aleatorio",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "pca",
        "titulo": "Resumir muchas columnas en componentes (PCA)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "mide_bien",
        "titulo": "Medir la fiabilidad de una escala",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_icc",
        "titulo": "Medir el acuerdo entre mediciones (ICC)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "variante_bland_altman",
        "titulo": "Medir si concuerdan dos métodos (Bland-Altman)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "supervivencia",
        "titulo": "Estimar el tiempo hasta un suceso",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "control_proceso",
        "titulo": "Comprobar la estabilidad de un proceso",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "benford",
        "titulo": "Comprobar los dígitos de los importes (Benford)",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "muestra_auditoria",
        "titulo": "Calcular una muestra de auditoría",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "meta_analisis",
        "titulo": "Combinar resultados de varios estudios",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
    {
        "pieza": "red_relaciones",
        "titulo": "Medir una red de relaciones",
        "clase_resultado": "tabla",
        "encaje": "directo",
        "tipos_contrato": ("tabla",),
    },
)


_POR_PIEZA_BANCO = {entrada["pieza"]: entrada for entrada in MAPEO_CATALOGO_BANCO}
# Legado: una pieza «filtrar» guardada en el banco R con tarjeta
# en el Dashboard sigue adaptándose igual; ya no se ofrece en el
# catálogo visible porque filtrar es oficio de Trabajo.
_POR_PIEZA_BANCO["filtrar"] = {
    "pieza": "filtrar",
    "titulo": "Filtrar",
    "clase_resultado": "tabla",
    "encaje": "directo",
    "tipos_contrato": ("tabla",),
}
