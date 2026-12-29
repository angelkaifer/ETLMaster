"""Preguntas en llano que pide cada patrón de tarea."""

from __future__ import annotations

# Qué se pregunta por patrón, en llano: la columna que empareja o
# agrupa y la columna que manda (importe, fecha o cantidad).
_PREGUNTA_CLAVE = {
    "unir": "¿Qué columna tienen en común tus dos archivos para emparejarlos?",
    "conciliar": "¿Por qué columna se empareja cada fila con la otra lista?",
    "anti_join": "¿Qué columna dice si una fila está en la otra lista?",
    "agrupar": "¿Por qué columna quieres agrupar el resumen?",
    "ranking": "¿Qué columna quieres ordenar de mayor a menor?",
    "ratio": "¿Entre qué cantidad quieres dividir? Escribe el nombre de "
    "esa columna (por ejemplo, alumnos u horas).",
    "vencimientos": "¿Qué columna lleva la fecha que vence?",
    "excepciones": "¿Qué columna dice si cada fila está bien o hay que "
    "revisarla? (por ejemplo, estado)",
    "reglas": "¿Qué columna dice si cada fila está bien o hay que revisarla? (por ejemplo, estado)",
    "deduplicar": "¿Qué columna dice que dos filas son la misma? (la que no debe repetirse)",
    "desdinamizar": "¿Qué columnas quieres pasar a filas? Escríbelas "
    "separadas por comas (por ejemplo, enero, febrero, marzo).",
    "apilar": "¿Cómo quieres llamar a la columna que dirá de qué archivo "
    "viene cada fila? (por ejemplo, mes u origen)",
}
_PREGUNTA_MEDIDA = {
    "unir": "¿Qué columna quieres traer de la otra lista?",
    "conciliar": "¿Qué columna lleva el importe que tiene que cuadrar?",
    "anti_join": "¿Qué columna quieres ver en la lista de los que faltan?",
    "agrupar": "¿Qué cantidad quieres sumar o contar en cada grupo?",
    "ranking": "¿Cuántos quieres ver en la lista de primeros?",
    "ratio": "¿Qué columna lleva el coste o el importe?",
    "vencimientos": "¿Desde cuántos días antes quieres el aviso?",
    "excepciones": "¿Qué cantidad quieres ver en las filas que hay que revisar?",
    "reglas": "¿Qué cantidad quieres ver en las filas que hay que revisar?",
    "deduplicar": "¿Qué cantidad lleva cada fila que se queda? Escribe el nombre de esa columna.",
    "desdinamizar": "¿Cómo se llama la columna que guardará el valor?",
    "apilar": "¿Qué cantidad quieres sumar después por cada origen?",
}


# Columna de la plantilla base que renombra cada respuesta de
# columna, por patrón: la respuesta se aplica de verdad sobre los
# huecos y los pasos (no es una anotación). Donde la pregunta es un
# número (días de aviso, cuántos en la lista) o una lista de columnas
# (pasar a filas) no hay objetivo único y no aparece aquí.
OBJETIVO_PREGUNTA_POR_PATRON: dict[str, dict[str, str]] = {
    "unir": {"columna-clave": "entidad", "columna-medida": "importe_secundario"},
    "conciliar": {"columna-clave": "entidad", "columna-medida": "importe"},
    "anti_join": {"columna-clave": "entidad", "columna-medida": "importe"},
    "agrupar": {"columna-clave": "entidad", "columna-medida": "importe"},
    "ranking": {"columna-clave": "importe"},
    "ratio": {"columna-clave": "base", "columna-medida": "importe"},
    "vencimientos": {"columna-clave": "vencimiento"},
    "excepciones": {"columna-clave": "estado", "columna-medida": "importe"},
    "reglas": {"columna-clave": "estado", "columna-medida": "importe"},
    "deduplicar": {"columna-clave": "entidad", "columna-medida": "importe"},
    "desdinamizar": {"columna-medida": "importe"},
    "apilar": {"columna-clave": "origen", "columna-medida": "importe"},
}


def preguntas_tarea(tarea: dict) -> list[dict]:
    """Preguntas simples para llegar a la tarea en segundos (máx. 5).

    Esquema de cada pregunta: ``id``, ``texto`` en llano con las
    palabras del sector, ``tipo`` (``archivo``, ``columna``,
    ``opcion`` o ``numero``), ``opciones`` si las hay, ``obligatoria``
    y ``mapea_a``: a qué hueco de la plantilla alimenta la respuesta
    (``fuente_principal``, ``columna_clave``, ``columna_medida``,
    ``periodo`` o ``apartar_errores``). La interfaz las pinta en
    orden; ninguna respuesta se inventa: sin responder, la plantilla
    se crea igual con sus huecos y todo editable en el lienzo.

    Solo se pregunta lo que se puede aplicar de verdad al crear:
    el nombre del archivo queda anotado en su hueco (el archivo se
    suelta después en Llegada, no se sube aquí), las columnas
    renombran la columna esperada y los pasos que la usan, el
    periodo queda anotado en el proyecto (no programa nada solo) y
    apartar errores solo se pregunta donde el flujo puede apartar
    o marcar (excepciones y reglas, que cambia la variante); en el
    resto de patrones no se promete un apartado sin regla concreta.
    Ninguna es obligatoria: saltarlas crea el proyecto igual.
    """
    patron = tarea["patron"]
    preguntas = [
        {
            "id": "archivo",
            "texto": (
                f"¿Cómo se llama tu archivo de {tarea['profesion']} "
                f"para «{tarea['nombre']}»? Solo queda anotado en su "
                "hueco; lo soltarás después en Llegada."
            ),
            "tipo": "archivo",
            "opciones": [],
            "obligatoria": False,
            "mapea_a": "fuente_principal",
        },
        {
            "id": "columna-clave",
            "texto": _PREGUNTA_CLAVE[patron],
            "tipo": "columna",
            "opciones": [],
            "obligatoria": False,
            "mapea_a": "columna_clave",
        },
        {
            "id": "columna-medida",
            "texto": _PREGUNTA_MEDIDA[patron],
            "tipo": "numero" if patron in {"ranking", "vencimientos"} else "columna",
            "opciones": [],
            "obligatoria": False,
            "mapea_a": "columna_medida",
        },
        {
            "id": "periodo",
            "texto": "¿Cada cuánto lo haces? Queda anotado en el proyecto; no programa nada solo.",
            "tipo": "opcion",
            "opciones": [tarea["frecuencia"], "cuando lo necesite"],
            "obligatoria": False,
            "mapea_a": "periodo",
        },
    ]
    if patron in {"excepciones", "reglas"}:
        detalle = f" ({tarea['errores_tipicos']})" if tarea["errores_tipicos"] else ""
        preguntas.append(
            {
                "id": "apartar-errores",
                "texto": (
                    "¿Apartamos las filas que no cumplan"
                    f"{detalle} para revisarlas "
                    "aparte, o las dejamos dentro marcadas?"
                ),
                "tipo": "opcion",
                "opciones": ["sí, apartarlas", "no, dejarlas dentro marcadas"],
                "obligatoria": False,
                "mapea_a": "apartar_errores",
            }
        )
    return preguntas


