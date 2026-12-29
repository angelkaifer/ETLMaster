"""Cuarentena de código importado y plan de medición de sesión R.

El código importado no se ejecuta hasta aprobar su huella SHA-256
exacta; cualquier cambio, aunque sea un espacio, es otra huella y
vuelve a cuarentena. El plan de medición declara qué medir y con qué
umbrales decidir, sin afirmar ninguna cifra.
"""

import hashlib

__all__ = [
    "estado_cuarentena",
    "huella_codigo",
    "plan_medicion_sesion_r",
]


def huella_codigo(texto: str) -> str:
    """SHA-256 hex del código tal cual (UTF-8, sin normalizar espacios)."""
    if not isinstance(texto, str):
        raise TypeError(f"codigo debe ser texto, no {type(texto).__name__}")
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def estado_cuarentena(codigo: str, huellas_aprobadas) -> dict:
    """Cuarentena de código importado: no se ejecuta hasta aprobación exacta.

    Solo la huella SHA-256 exacta del código tal cual lo saca de
    cuarentena; cualquier cambio, aunque sea un espacio, es otra huella
    y vuelve a cuarentena. Esta función no ejecuta nada.
    """
    huella = huella_codigo(codigo)
    aprobadas = set()
    for aprobada in huellas_aprobadas or ():
        if not isinstance(aprobada, str):
            raise TypeError("cada huella aprobada debe ser texto")
        aprobadas.add(aprobada.strip().lower())
    aprobado = huella in aprobadas
    return {
        "huella": huella,
        "estado": "aprobado" if aprobado else "en_cuarentena",
        "puede_ejecutar": aprobado,
        "motivo": (
            "Huella exacta aprobada: puede ejecutarse."
            if aprobado
            else "Código importado en cuarentena: no ejecutar hasta aprobar su huella exacta."
        ),
    }


def plan_medicion_sesion_r() -> dict:
    """Plan de medición arranque Rscript vs sesión persistente, SIN medir.

    Hoy cada pieza arranca un ``Rscript --vanilla`` nuevo y no está medido
    en Windows cuánto tarda el arranque en frío. Esto es el
    plan y los umbrales de decisión propuestos; no afirma ninguna cifra.
    """
    return {
        "estado": "sin_medir",
        "mediciones_realizadas": False,
        "resultados": None,
        "pregunta": (
            "¿Duele el arranque de Rscript por pieza lo bastante para "
            "justificar una sesión R persistente por proyecto?"
        ),
        "entorno": "Windows, con R guiado fijado, equipo y antivirus reales",
        "metricas": [
            {
                "id": "arranque_frio_ms",
                "nombre": "Arranque en frío de Rscript",
                "como": "primer proceso tras reiniciar sesión/equipo, hasta responder",
            },
            {
                "id": "arranque_caliente_ms",
                "nombre": "Arranque en caliente de Rscript",
                "como": "procesos siguientes, con caché del sistema ya caliente",
            },
            {
                "id": "tiempo_por_pieza_ms",
                "nombre": "Tiempo por pieza ejecutada",
                "como": "de pulsar ejecutar a resultado, por pieza representativa",
            },
            {
                "id": "sesion_persistente_ms",
                "nombre": "Respuesta en sesión persistente",
                "como": "misma pieza en sesión ya arrancada, sin rearranque",
            },
            {
                "id": "memoria_mb",
                "nombre": "Memoria del proceso/sesión",
                "como": "pico de memoria de Rscript y de la sesión persistente",
            },
            {
                "id": "reinicios_y_errores",
                "nombre": "Reinicios y errores de sesión",
                "como": "cuántas veces la sesión muere o hay que reiniciarla por error",
            },
        ],
        "protocolo": [
            "Medir frío y caliente por separado; nunca mezclarlos en una media.",
            "Al menos 10 arranques calientes y 3 fríos por pieza representativa.",
            "Resumir con mediana y p95, no solo media.",
            "Mismos datos y misma pieza en proceso nuevo y en sesión persistente.",
            "Anotar versión de R, equipo y si el antivirus inspecciona el proceso.",
        ],
        "umbrales_decision": [
            {
                "id": "seguir_proceso_por_pieza",
                "condicion": "p95 de arranque caliente <= 500 ms o ahorro de sesión < 30 % "
                "del tiempo por pieza",
                "decision": "seguir con un Rscript por pieza: aísla fallos y no guarda estado",
            },
            {
                "id": "evaluar_sesion_persistente",
                "condicion": "p95 de arranque caliente > 2000 ms y la sesión ahorra "
                ">= 50 % del tiempo por pieza en piezas frecuentes",
                "decision": "evaluar sesión persistente por proyecto, con reinicio ante "
                "error y sin estado compartido entre piezas sin declarar",
            },
            {
                "id": "zona_gris",
                "condicion": "entre ambos umbrales",
                "decision": "no optimizar todavía: medir con más piezas y en más equipos",
            },
        ],
        "riesgos_sesion_persistente": [
            "Estado entre piezas: variables o paquetes de una pieza contaminan la siguiente.",
            "Un cuelgue de la sesión afecta a todas las piezas del proyecto.",
            "Hay que definir reinicio ante error y limpieza de entorno por pieza.",
        ],
        "nota": "Umbrales propuestos para decidir tras medir; ninguna cifra está medida aún.",
    }
