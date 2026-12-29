"""Preguntas guiadas, problemas frecuentes y paquetes R cerrados.

Las 50 preguntas guiadas enlazan cada pregunta de negocio con su pieza
y su banco. Los 54 problemas frecuentes agrupan las bases y las
preguntas de análisis e informes. El catálogo de paquetes R es cerrado:
versión y huella se fijan contra CRAN oficial, nunca se inventan.
"""

from .bases import _BASE_POR_ID, PLANTILLAS_GENERALES
from .fichas import _DESTINO_PREGUNTA

__all__ = [
    "PAQUETES_R_CERRADO",
    "PREGUNTAS_GUIADAS",
    "PROBLEMAS",
]


# fmt: off
# estado_hoy, estado destino, destino_tipo, destino nombre o base_id, nota)
_PREGUNTAS = [
    ("Resumir y describir", "¿Cómo es esta columna?",
     "media, mediana, dispersión, cuartiles, extremos",
     "Exploración y descriptivos de una columna", "pieza", "pieza", "pieza", "Descriptivos", ""),
    ("Resumir y describir", "¿Cuántos hay de cada valor y qué %?", "",
     "Frecuencias y porcentajes por valor", "pieza", "pieza", "pieza", "Frecuencias", ""),
    ("Resumir y describir", "¿Cuál es el total/media por grupo, sede o mes?", "",
     "Agrupar y resumir por grupo", "pieza", "pieza", "pieza",
     "Agrupar y resumir", ""),
    ("Resumir y describir", "¿Qué parte del total es cada grupo?", "",
     "Porcentaje sobre el total", "pieza", "variante", "variante",
     "Agrupar y resumir: porcentaje del total", ""),
    ("Resumir y describir", "¿Cuáles son los N mayores/menores?", "",
     "Los N primeros de una lista", "nodo_trabajo", "plantilla", "plantilla",
     "gen-ranking-n-primeros", "Hoy: ordenar + primeras filas."),
    ("Resumir y describir", "¿Hay valores raros o atípicos?", "",
     "Distribución de una columna en gráfico", "pieza", "variante", "variante",
     "Descriptivos: valores raros", "Gráfico de caja y descriptivos."),
    ("Resumir y describir", "¿Cómo se reparte, es normal?", "histograma/densidad",
     "Gráficos de exploración de una columna", "pieza", "variante", "variante",
     "Gráfico de investigación: histograma/densidad", ""),
    ("Comparar", "¿Difieren dos grupos?", "t/Mann-Whitney, efecto Cohen",
     "Comparar medias de dos grupos", "pieza", "pieza", "pieza", "Comparar grupos", ""),
    ("Comparar", "¿Difieren más de dos grupos?", "ANOVA y post-hoc",
     "Comparar medias de varios grupos", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: más de dos (ANOVA)", "Hueco de pieza hoy."),
    ("Comparar", "¿Cambió antes/después en los mismos?", "pareadas",
     "Comparar antes y después en los mismos casos", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: pareadas", "Hueco de pieza hoy; emparejar por clave."),
    ("Comparar", "¿Difiere de un valor de referencia?", "una muestra",
     "Comparar una media con un valor de referencia", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: contra referencia", ""),
    ("Comparar", "¿Son equivalentes dentro de un margen?", "TOST",
     "Comprobar que dos medias son equivalentes", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: equivalencia TOST", "El margen lo pone el usuario, sin defecto."),
    ("Comparar", "¿Comparar ajustando por otra variable?", "ANCOVA",
     "Comparar medias ajustando por otra columna", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: ajustando (ANCOVA)", ""),
    ("Comparar", "¿Varias respuestas a la vez?", "MANOVA",
     "Comparar varios resultados a la vez entre grupos", "solo_codigo_r", "variante", "variante",
     "Comparar grupos: varias respuestas (MANOVA)", ""),
    ("Comparar", "¿Grupos dentro de centros/personas?", "mixtos",
     "Medidas repetidas y grupos anidados", "solo_codigo_r", "pieza", "pieza",
     "Modelos mixtos (intercepto por grupo)", "Paquete CRAN fijado: lme4."),
    ("Relacionar y predecir", "¿Se relacionan dos cantidades?",
     "Pearson/Spearman + intervalo", "Regresión y correlación entre columnas",
     "pieza", "pieza", "pieza", "Correlación", ""),
    ("Relacionar y predecir", "¿Cuánto influye X en Y?", "regresión lineal, residuos",
     "Regresión lineal con su ajuste", "pieza", "pieza", "pieza", "Regresión lineal", ""),
    ("Relacionar y predecir", "¿Qué hace probable que sí/no?", "logística",
     "Prever un sí/no a partir de otras columnas", "solo_codigo_r", "variante", "variante",
     "Regresión: logística sí/no", "Hueco de pieza hoy."),
    ("Relacionar y predecir", "¿Conteos o tasas?", "Poisson/GLM",
     "Modelo general con factores y columnas numéricas", "solo_codigo_r", "variante", "variante",
     "Regresión: conteos/tasas Poisson", ""),
    ("Relacionar y predecir", "¿Efecto a través de otra variable?",
     "mediación/moderación", "Mediación y moderación entre columnas",
     "solo_codigo_r", "pieza", "pieza", "Mediación",
     "Moderación: variante de Regresión con interacción."),
    ("Relacionar y predecir", "¿Segmentos naturales de clientes?", "clustering",
     "Segmentar casos parecidos en grupos", "solo_codigo_r", "pieza", "pieza",
     "Segmentos (clustering)", "Hueco de pieza hoy."),
    ("Relacionar y predecir", "¿Clasificar/predecir con reglas?",
     "árbol, random forest", "Clasificar y prever con reglas", "solo_codigo_r", "pieza", "pieza",
     "Predecir/clasificar (árbol)", "Random forest: variante con ranger fijado."),
    ("Relacionar y predecir", "¿Dimensiones ocultas de una encuesta?", "PCA/factorial",
     "Análisis factorial y de componentes", "solo_codigo_r", "pieza", "pieza",
     "PCA (resumir columnas)", "Factorial: comodín declarado «Mi código R»."),
    ("Relacionar y predecir", "¿La escala mide bien?",
     "fiabilidad alfa/ICC/Bland-Altman", "Fiabilidad de una escala de preguntas",
     "solo_codigo_r", "pieza", "pieza", "¿Mide bien? (alfa)",
     "ICC y Bland-Altman: variantes suyas."),
    ("Proporciones y conteos", "¿Dependen dos categorías?", "chi-cuadrado/Fisher",
     "Tabla cruzada de dos columnas", "pieza", "pieza", "pieza",
     "Tabla de contingencia", ""),
    ("Proporciones y conteos", "¿La proporción difiere de lo esperado?", "binomial",
     "Proporción observada frente a la esperada", "solo_codigo_r", "variante", "variante",
     "Frecuencias: proporción vs esperado", ""),
    ("Proporciones y conteos", "¿A/B cuál convierte más?", "",
     "Comparar dos variantes con su intervalo", "solo_codigo_r", "variante", "variante",
     "Contingencia: A/B", ""),
    ("Proporciones y conteos", "¿Cambió la proporción antes/después?", "McNemar",
     "Frecuencias de una columna", "solo_codigo_r", "variante", "variante",
     "Pareadas categóricas: McNemar", "Emparejar por clave."),
    ("Proporciones y conteos", "Intervalo de una proporción", "",
     "Estimación con intervalos de confianza", "solo_codigo_r", "variante", "variante",
     "Frecuencias: intervalo de proporción", ""),
    ("Tiempo y previsión", "¿Cómo evoluciona y qué viene?",
     "tendencia/estacional/previsión con intervalo", "Previsión con intervalo de confianza",
     "pieza", "pieza", "pieza", "Serie temporal", ""),
    ("Tiempo y previsión", "¿ARIMA/estacionariedad/espectral?", "",
     "Serie temporal y su previsión", "solo_codigo_r", "variante", "variante",
     "Serie temporal: previsión ARIMA", "Intervalo siempre, nunca cifra única."),
    ("Tiempo y previsión", "¿Cuánto tardan en irse/fallar?",
     "supervivencia Kaplan-Meier/Cox", "Tiempo hasta un evento y supervivencia",
     "solo_codigo_r", "pieza", "pieza", "Supervivencia (cuánto dura hasta que…)", ""),
    ("Tiempo y previsión", "¿Acumulado/media móvil/variación %?", "",
     "Total acumulado y medias móviles", "nodo_trabajo", "plantilla", "plantilla",
     "gen-acumulado-media-movil", ""),
    ("Calidad, auditoría y control", "¿El proceso está bajo control?",
     "gráficos de control/capacidad", "Control de calidad y límites de proceso",
     "solo_codigo_r", "pieza", "pieza", "Control de proceso", "Hueco hoy."),
    ("Calidad, auditoría y control", "¿Cifras inventadas?", "ley de Benford",
     "Muestreo y revisión", "solo_codigo_r", "pieza", "pieza", "Auditoría de datos (Benford)",
     "Salida «revisar», nunca «fraude»."),
    ("Calidad, auditoría y control", "¿Muestra de auditoría y plan?",
     "acceptance sampling", "Muestreo y revisión", "solo_codigo_r", "pieza", "pieza",
     "Muestra de auditoría", ""),
    ("Calidad, auditoría y control", "¿Cuántos necesito para detectar el efecto?",
     "potencia/tamaño muestral", "Tamaño de muestra y potencia del contraste",
     "solo_codigo_r", "variante", "variante", "Comparar grupos: potencia/tamaño", ""),
    ("Síntesis de estudios", "¿Qué dicen varios estudios juntos?",
     "meta-análisis, forest/funnel", "Combinar resultados de varios estudios",
     "solo_codigo_r", "pieza", "pieza", "Meta-análisis", "Paquete CRAN fijado: metafor."),
    ("Síntesis de estudios", "¿Evidencia bayesiana a favor/en contra?", "Bayes factor",
     "Análisis bayesiano con factor de Bayes", "solo_codigo_r", "comodin", "comodin", "Mi código R",
     "Comodín declarado: la prior es la decisión, sin defecto seguro."),
    ("Informes y gráficos",
     "Gráfico barras/línea/dispersión/caja/histograma con tabla exacta detrás", "",
     "Gráfico para el informe", "pieza", "pieza", "pieza", "Gráfico", ""),
    ("Informes y gráficos", "Informe con cifras en texto que se actualizan", "",
     "Tabla lista para el informe", "pieza", "pieza", "pieza", "Texto con huecos", ""),
    ("Informes y gráficos", "Dashboard que se refresca al recargar datos", "",
     "Enviar al panel de informes", "pieza", "pieza", "pieza", "Enviar a dashboard", ""),
    ("Informes y gráficos", "Mapa por zona", "",
     "Mapa por territorio", "sin_cartografia_hoy", "comodin", "comodin",
     "Mi código R", "Hueco de datos: sin cartografía ni licencias hoy; no se promete."),
    ("Informes y gráficos", "Red de relaciones entre variables/personas", "",
     "Red de relaciones entre columnas", "solo_codigo_r", "pieza", "pieza", "Gráfico de red",
     "Paquete CRAN fijado: igraph (fuera del catálogo cerrado)."),
    ("Preparación guiada que alimenta el análisis", "¿Qué filas faltan de las esperadas?",
     "anti-join/esperadas", "Filas sin pareja al cruzar dos tablas",
     "nodo_trabajo", "plantilla", "plantilla", "gen-combinaciones-esperadas",
     "También sec-sin-pareja."),
    ("Preparación guiada que alimenta el análisis",
     "¿Nombres casi iguales son el mismo?", "matching difuso",
     "Cruce aproximado de nombres parecidos", "nodo_trabajo", "plantilla", "plantilla",
     "gen-buscar-parecidos", "El nodo propone, no fusiona solo."),
    ("Preparación guiada que alimenta el análisis", "¿Qué cambió entre dos meses?",
     "SCD2", "Foto de los datos en cada pasada",
     "nodo_trabajo", "plantilla", "plantilla", "gen-comparar-dos-archivos", ""),
    ("Preparación guiada que alimenta el análisis", "¿Precio que valía en la fecha?",
     "as-of", "Valor vigente en cada fecha", "nodo_trabajo", "plantilla", "plantilla",
     "gen-valor-vigente-fecha", ""),
    ("Preparación guiada que alimenta el análisis", "¿Repartir un total por peso?",
     "prorrateo", "Columna calculada con una fórmula", "nodo_trabajo", "plantilla", "plantilla",
     "sec-prorrateo-reparto", ""),
    ("Preparación guiada que alimenta el análisis",
     "¿Repetir el cierre por cliente/sede?", "macro/parámetros",
     "Repetir el mismo paso para cada grupo", "nodo_trabajo", "plantilla", "plantilla",
     "sec-repetir-por-grupo", ""),
]


PREGUNTAS_GUIADAS: tuple[dict, ...] = tuple(
    {
        "id": f"pregunta-{i:02d}",
        "numero": i,
        "familia": familia,
        "pregunta": pregunta,
        "detalle": detalle,
        "evidencia": evidencia,
        "estado_hoy": estado_hoy,
        "estado": estado,
        "destino_tipo": destino_tipo,
        "destino": destino,
        "plantilla_base_id": destino if destino in _BASE_POR_ID else None,
        "destinos": [dict(d) for d in _DESTINO_PREGUNTA[i]],
        "destino_banco": _DESTINO_PREGUNTA[i][0]["banco"],
        "destino_pieza_id": _DESTINO_PREGUNTA[i][0]["pieza_id"],
        "nota": nota,
        "sin_r": "Sin R no hay contraste ni intervalo inventado: el banco queda en gris.",
    }
    for i, (familia, pregunta, detalle, evidencia, estado_hoy, estado, destino_tipo,
            destino, nota) in enumerate(_PREGUNTAS, start=1)
)

# 16 problemas de análisis e informes: agrupan las 29 preguntas
# que ninguna base nombra por sí sola.
_ANALISIS = [
    ("Más de dos grupos: ¿cuáles difieren?", "Comparar", [9], "variante"),
    ("Comparar ajustando, varias respuestas o grupos dentro de centros",
     "Comparar", [13, 14, 15], "variante_o_pieza"),
    ("Antes y después en los mismos", "Comparar", [10], "variante"),
    ("Contra un valor de referencia o equivalentes en un margen",
     "Comparar", [11, 12], "variante"),
    ("Qué hace probable que sí/no, y conteos o tasas",
     "Relacionar y predecir", [18, 19], "variante"),
    ("Efecto a través de otra variable o que depende de otra",
     "Relacionar y predecir", [20], "pieza_o_variante"),
    ("Segmentos naturales de clientes", "Relacionar y predecir", [21], "pieza"),
    ("Clasificar y predecir con reglas", "Relacionar y predecir", [22], "pieza"),
    ("Encuesta: dimensiones ocultas y si la escala mide bien",
     "Relacionar y predecir", [23, 24], "pieza"),
    ("Proporción contra lo esperado y su intervalo",
     "Proporciones y conteos", [26, 29], "variante"),
    ("A/B: cuál convierte más, y cambio de proporción antes/después",
     "Proporciones y conteos", [27, 28], "variante"),
    ("Evolución con previsión y serie avanzada", "Tiempo y previsión", [30, 31],
     "pieza_o_variante"),
    ("Cuánto tarda en irse o fallar", "Tiempo y previsión", [32], "pieza"),
    ("Proceso bajo control y capacidad", "Calidad, auditoría y control", [34], "pieza"),
    ("Auditoría de cifras, muestra y cuántos necesito",
     "Calidad, auditoría y control", [35, 36, 37], "pieza_o_variante"),
    ("Varios estudios juntos, Bayes, mapa por zona y red de relaciones",
     "Síntesis e informes", [38, 39, 43, 44], "pieza_y_comodin_declarado"),
]

PROBLEMAS: tuple[dict, ...] = tuple(
    [
        {
            "id": f"prob-op-{p['numero_inventario']:02d}",
            "nombre": p["nombre"],
            "familia": p["familia"],
            "origen": "inventario_operaciones",
            "plantilla_base_id": p["id"],
            "pregunta_id": None,
            "pregunta_ids": [],
            "estado": p["estado"],
        }
        for p in PLANTILLAS_GENERALES
    ]
    + [
        {
            "id": f"prob-analisis-{i:02d}",
            "nombre": nombre,
            "familia": familia,
            "origen": "preguntas_guiadas_analisis_informes",
            "plantilla_base_id": "gen-estadistica-comparada",
            "pregunta_id": f"pregunta-{numeros[0]:02d}",
            "pregunta_ids": [f"pregunta-{n:02d}" for n in numeros],
            "estado": estado,
        }
        for i, (nombre, familia, numeros, estado) in enumerate(_ANALISIS, start=1)
    ]
)

# Catálogo cerrado R: 17 entradas CRAN (dos agrupan pareja de
# paquetes: lme4+lmerTest y sf+ggplot2) y 6 recomendados que viajan
# con R. Versión y SHA-256 se fijan contra CRAN oficial.
_RIESGO_GPL = (
    "pendiente_dictamen_judicial: mayoría GPL; uso como proceso externo "
    "Rscript sin enlazar código en la app, avisos/licencias incluidos, "
    "descarga de CRAN oficial con consentimiento y sin redistribución "
    "propia; no afirmar compatibilidad EUPL-1.2 sin dictamen"
)
_RIESGO_MIT = (
    "licencia permisiva típica; registrar licencia exacta y avisos al "
    "fijar contra CRAN, dentro del mismo dictamen del catálogo"
)
_CRAN = [
    ("emmeans", ["emmeans"], ["post-hoc y medias ajustadas ANOVA/ANCOVA/mixtos"], "GPL-2/3"),
    ("lme4 + lmerTest", ["lme4", "lmerTest"], ["mixtos guiados con p"], "GPL-2/3"),
    ("psych", ["psych"], ["factorial exploratorio", "fiabilidad alfa/omega", "ICC"],
     "GPL-2/3"),
    ("forecast", ["forecast"], ["ARIMA/ETS automático con intervalo"], "GPL-3"),
    ("ranger", ["ranger"], ["random forest rápido"], "GPL-3"),
    ("pROC", ["pROC"], ["ROC/AUC logística"], "GPL-3"),
    ("mediation", ["mediation"], ["mediación/moderación guiada"], "GPL-2/3"),
    ("survey", ["survey"], ["encuestas con diseño declarado"], "GPL-2/3"),
    ("metafor", ["metafor"], ["meta-análisis forest/funnel"], "GPL-2/3"),
    ("qcc", ["qcc"], ["control de proceso y capacidad"], "GPL-2/3"),
    ("sf + ggplot2", ["sf", "ggplot2"], ["mapa coropletas", "gráficos"],
     "GPL-2/MIT (sf), MIT (ggplot2)"),
    ("BayesFactor", ["BayesFactor"], ["factor de Bayes simple, prior declarado"], "GPL-2"),
    ("TOSTER", ["TOSTER"], ["equivalencia guiada"], "GPL-3"),
    ("jfa", ["jfa"], ["muestreo de auditoría"], "GPL-3"),
    ("effectsize", ["effectsize"], ["tamaños de efecto unificados"], "MIT"),
    ("irr", ["irr"], ["acuerdo entre evaluadores kappa/ICC"], "GPL-2/3"),
    ("FactoMineR", ["FactoMineR"], ["PCA/factorial con gráficos"], "GPL-2/3"),
]
_RECOMENDADOS = [
    ("survival", ["supervivencia Kaplan-Meier/Cox"]),
    ("cluster", ["clustering"]),
    ("MASS", ["sobredispersión", "LDA"]),
    ("rpart", ["árbol de decisión"]),
    ("nnet", ["red neuronal simple / multinomial"]),
    ("boot", ["bootstrap (mediación)"]),
]

PAQUETES_R_CERRADO: tuple[dict, ...] = tuple(
    [
        {
            "nombre": nombre,
            "paquetes": paquetes,
            "origen": "cran",
            "piezas": piezas,
            "licencia_tipica": licencia,
            "version": None,
            "sha256": None,
            "estado": "pendiente_fijar_contra_cran",
            "riesgo_legal": _RIESGO_MIT if licencia == "MIT" else _RIESGO_GPL,
            "dictamen_pendiente": True,
            "nota": (
                "Alternativa: fable; se fija una de las dos."
                if nombre == "forecast" else
                "Binario oficial CRAN Windows/macOS verificado al fijar; nunca fuente ni Rtools."
            ),
        }
        for nombre, paquetes, piezas, licencia in _CRAN
    ]
    + [
        {
            "nombre": nombre,
            "paquetes": [nombre],
            "origen": "recomendado_que_viaja_con_r",
            "piezas": piezas,
            "licencia_tipica": None,
            "version": None,
            "sha256": None,
            "estado": "viaja_con_r_sin_descarga",
            "riesgo_legal": (
                "viaja con la instalación oficial de R; licencia exacta a "
                "registrar con la versión de R fijada, sin descarga extra"
            ),
            "dictamen_pendiente": True,
            "nota": "Cero descarga extra; declararlo y probarlo en Windows.",
        }
        for nombre, piezas in _RECOMENDADOS
    ]
)

# fmt: on
