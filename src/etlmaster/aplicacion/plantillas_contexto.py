"""Plantillas contextualizadas: respuestas y banco inicial.

Las preguntas de contexto se validan antes de crear nada y el
proyecto nace con su flujo, su banco y sus fuentes de ejemplo
declaradas como tales.
"""

from etlmaster.banco_r import banco as banco_mod
from etlmaster.buscador.cuarentena import huella_codigo
from etlmaster.dominio.piezas_banco import CableBanco, PiezaBanco

from .comun import _nuevo_id, _paso_accion


def _validar_respuestas_contextualizada(plantilla: dict, respuestas) -> dict:
    """Respuestas del asistente de preguntas, validadas en llano.

    Solo las contextualizadas tienen preguntas; responder a una
    plantilla sin preguntas o a una pregunta que no existe es un
    error claro, nunca se ignora en silencio. Vacío = sin responder
    (saltar preguntas crea el proyecto igual, sin castigo).
    """
    if respuestas is None:
        return {}
    if not isinstance(respuestas, dict):
        raise ValueError("Las respuestas a las preguntas deben venir como un diccionario.")
    limpias: dict = {}
    for clave, valor in respuestas.items():
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            continue
        limpias[clave] = valor
    if not limpias:
        return {}
    if not plantilla.get("contextualizada"):
        raise ValueError(
            "Esta plantilla no tiene preguntas simples: no se pueden "
            "aplicar respuestas. Créala sin respuestas."
        )
    preguntas = {p["id"]: p for p in plantilla.get("preguntas") or []}
    desconocidas = [c for c in limpias if c not in preguntas]
    if desconocidas:
        raise ValueError(
            "Esas preguntas no son de esta plantilla: "
            + ", ".join(str(c) for c in desconocidas)
            + ". No se ha creado nada."
        )
    patron = plantilla.get("patron")
    salida: dict = {}
    for pregunta_id, valor in limpias.items():
        pregunta = preguntas[pregunta_id]
        tipo = pregunta["tipo"]
        if isinstance(valor, bool):
            raise ValueError(f"La respuesta a «{pregunta['texto']}» no se entiende.")
        if tipo == "opcion":
            texto = str(valor).strip()
            if texto not in pregunta["opciones"]:
                raise ValueError(
                    "Elige una de las opciones de «"
                    + pregunta["texto"]
                    + "»: "
                    + " o ".join(pregunta["opciones"])
                    + ". No se ha creado nada."
                )
            salida[pregunta_id] = texto
        elif tipo == "numero":
            try:
                numero = int(str(valor).strip())
            except ValueError:
                raise ValueError(
                    f"«{pregunta['texto']}» necesita un número entero. No se ha creado nada."
                ) from None
            limite = 365 if patron == "vencimientos" else 1000
            if not 1 <= numero <= limite:
                raise ValueError(
                    f"«{pregunta['texto']}» debe estar entre 1 y {limite}. No se ha creado nada."
                )
            salida[pregunta_id] = numero
        elif tipo == "archivo":
            texto = str(valor).strip()
            if len(texto) > 120 or any(c in texto for c in "/\\"):
                raise ValueError(
                    "Escribe solo el nombre del archivo (sin carpetas), "
                    "tal como se llama. No se ha creado nada."
                )
            salida[pregunta_id] = texto
        elif patron == "desdinamizar" and pregunta_id == "columna-clave":
            nombres = [n.strip() for n in str(valor).split(",") if n.strip()]
            if not nombres:
                raise ValueError(
                    "Escribe al menos una columna que pasar a filas, "
                    "separadas por comas. No se ha creado nada."
                )
            if len({n.casefold() for n in nombres}) != len(nombres):
                raise ValueError(
                    "Las columnas que pasan a filas están repetidas. "
                    "Deja cada una una sola vez; no se ha creado nada."
                )
            for nombre in nombres:
                if len(nombre) > 80 or any(c in nombre for c in "[]"):
                    raise ValueError(
                        f"«{nombre}» no vale como nombre de columna. No se ha creado nada."
                    )
                if nombre.casefold() == "entidad":
                    raise ValueError(
                        "La columna que identifica cada fila no pasa a "
                        "filas: escribe las columnas de valores (por "
                        "ejemplo, los meses). No se ha creado nada."
                    )
            salida[pregunta_id] = nombres
        else:  # columna
            texto = str(valor).strip()
            if len(texto) > 80 or any(c in texto for c in "[],"):
                raise ValueError(
                    "Escribe el nombre de una sola columna, tal cual "
                    "viene en tu archivo. No se ha creado nada."
                )
            salida[pregunta_id] = texto
    return salida


def _renombrar_columna_plantilla(plantilla: dict, viejo: str, nuevo: str) -> None:
    """Renombra una columna esperada en huecos, pasos e informe."""
    if viejo == nuevo:
        return
    existentes = {nombre for fuente in plantilla["fuentes"] for nombre, _tipo in fuente["columnas"]}
    if nuevo in existentes:
        raise ValueError(
            f"Ya hay una columna esperada llamada «{nuevo}» en esta "
            "plantilla. Elige el nombre tal cual viene en tu archivo; "
            "no se ha creado nada."
        )

    def transformar(valor):
        if isinstance(valor, str):
            if valor == viejo:
                return nuevo
            return valor.replace(f"[{viejo}]", f"[{nuevo}]")
        if isinstance(valor, list):
            return [transformar(v) for v in valor]
        if isinstance(valor, dict):
            return {c: transformar(v) for c, v in valor.items()}
        return valor

    for fuente in plantilla["fuentes"]:
        fuente["columnas"] = [
            (nuevo if nombre == viejo else nombre, tipo) for nombre, tipo in fuente["columnas"]
        ]
    for paso in plantilla["pasos"]:
        paso["parametros"] = transformar(paso["parametros"])
    if plantilla.get("informe"):
        plantilla["informe"] = transformar(plantilla["informe"])


def _aplicar_respuestas_contextualizada(plantilla: dict, respuestas: dict) -> list[str]:
    """Aplica las respuestas sobre el flujo ya montado con su variante.

    Cada respuesta cambia algo real: el archivo queda anotado en su
    hueco (se suelta después en Llegada), las columnas renombran la
    columna esperada y los pasos que la usan, el número ajusta su
    paso (días de aviso o cuántos en la lista) y el periodo queda
    anotado en la descripción del proyecto. Devuelve notas llanas
    de lo aplicado, para la actividad y la guía.
    """
    from etlmaster.trabajo.registro_tareas import OBJETIVO_PREGUNTA_POR_PATRON

    patron = plantilla.get("patron")
    objetivos = OBJETIVO_PREGUNTA_POR_PATRON.get(patron, {})
    notas: list[str] = []
    for pregunta_id in ("columna-clave", "columna-medida"):
        if pregunta_id not in respuestas:
            continue
        valor = respuestas[pregunta_id]
        if patron == "desdinamizar" and pregunta_id == "columna-clave":
            nombres = list(valor)
            fuente = plantilla["fuentes"][0]
            identifica = fuente["columnas"][0]
            fuente["columnas"] = [identifica, *[(n, "numero") for n in nombres]]
            paso = _paso_accion(plantilla, "columnas_a_filas")
            if paso is not None:
                paso["parametros"]["columnas"] = nombres
            notas.append("columnas que pasan a filas: " + ", ".join(nombres))
        elif isinstance(valor, int):
            if patron == "vencimientos":
                paso = _paso_accion(plantilla, "vencimientos_caducidades")
                if paso is not None:
                    paso["parametros"]["umbral_proximo"] = valor
                    if int(paso["parametros"].get("umbral_urgente") or 7) > valor:
                        paso["parametros"]["umbral_urgente"] = valor
                notas.append(f"aviso de vencimiento desde {valor} días antes")
            elif patron == "ranking":
                paso = _paso_accion(plantilla, "tomar_muestra")
                if paso is not None:
                    paso["parametros"]["cantidad"] = valor
                notas.append(f"lista de primeros: {valor}")
        else:
            viejo = objetivos[pregunta_id]
            _renombrar_columna_plantilla(plantilla, viejo, valor)
            if patron == "apilar" and pregunta_id == "columna-clave":
                paso = _paso_accion(plantilla, "apilar")
                if paso is not None:
                    paso["parametros"]["nombre_columna_origen"] = valor
                    paso["parametros"]["columna_origen"] = True
            if patron == "deduplicar" and pregunta_id == "columna-clave":
                paso = _paso_accion(plantilla, "quitar_duplicados")
                if paso is not None:
                    paso["parametros"]["columnas"] = [valor]
            notas.append(f"columna «{valor}» en vez de «{viejo}»")
    if "archivo" in respuestas:
        plantilla["fuentes"][0]["nombre"] = respuestas["archivo"]
        notas.append(
            f"archivo anotado en su hueco: «{respuestas['archivo']}» "
            "(suéltalo en Llegada para cargar sus datos)"
        )
    if "periodo" in respuestas:
        plantilla["descripcion"] = (
            plantilla["descripcion"].rstrip()
            + f" Ritmo anotado al crearla: {respuestas['periodo']} "
            "(no programa nada solo)."
        )
        notas.append(f"ritmo anotado: {respuestas['periodo']}")
    if "apartar-errores" in respuestas:
        notas.append(
            "filas que no cumplan: apartadas para revisarlas"
            if respuestas["apartar-errores"].startswith("sí")
            else "filas que no cumplan: dentro, marcadas"
        )
    # Huecos al día con los nombres ya renombrados.
    profesion = (plantilla.get("tipos_negocio") or ["tu sector"])[0]
    for indice, fuente in enumerate(plantilla["fuentes"]):
        columnas = ", ".join(nombre for nombre, _tipo in fuente["columnas"])
        if indice == 0 and "archivo" in respuestas:
            fuente["hueco"] = (
                f"Suelta aquí «{respuestas['archivo']}» — CSV o Excel "
                f"con {columnas}. Aún sin cargar"
            )
        else:
            fuente["hueco"] = (
                f"Suelta aquí tu archivo de {profesion} para "
                f"«{plantilla['nombre']}» — CSV o Excel con {columnas}. "
                "Aún sin cargar"
            )
    return notas


def _filas_ejemplo_plantilla(columnas) -> list[dict]:
    """Filas ficticias coherentes para partir con un ejemplo.

    El mismo nombre de columna recibe los mismos valores en cada
    fuente, para que un cruce por esa columna empareje de verdad.
    """
    muestras = {
        "texto": ["Alfa", "Bravo", "Charlie", "Delta", "Eco", "Faro"],
        "entero": [1, 2, 3, 4, 5, 6],
        "numero": [120.5, 85.0, 240.75, 60.0, 310.2, 45.9],
        "porcentaje": [10.0, 20.0, 15.5, 5.0, 30.0, 12.5],
        "fecha": [
            "2026-01-05",
            "2026-01-12",
            "2026-02-03",
            "2026-02-18",
            "2026-03-02",
            "2026-03-15",
        ],
        "fecha_hora": [
            "2026-01-05T09:30:00",
            "2026-01-12T10:00:00",
            "2026-02-03T11:15:00",
            "2026-02-18T12:00:00",
            "2026-03-02T09:00:00",
            "2026-03-15T13:45:00",
        ],
        "hora": ["09:30", "10:00", "11:15", "12:00", "13:45", "16:20"],
        "si_no": [True, False, True, True, False, True],
        "email": [
            "ana@ejemplo.es",
            "luis@ejemplo.es",
            "marta@ejemplo.es",
            "pablo@ejemplo.es",
            "lucia@ejemplo.es",
            "diego@ejemplo.es",
        ],
        "url": ["https://ejemplo.es"] * 6,
        "duracion": [30, 45, 60, 90, 15, 120],
    }
    filas = []
    for indice in range(6):
        fila = {}
        for columna in columnas:
            nombre = columna.nombre.casefold()
            if any(clave in nombre for clave in ("cliente", "nombre", "proveedor")):
                fila[columna.nombre] = muestras["texto"][indice]
            elif any(clave in nombre for clave in ("importe", "precio", "total", "coste", "venta")):
                fila[columna.nombre] = muestras["numero"][indice]
            elif "fecha" in nombre:
                fila[columna.nombre] = muestras["fecha"][indice]
            elif any(clave in nombre for clave in ("cantidad", "unidades", "stock")):
                fila[columna.nombre] = muestras["entero"][indice]
            else:
                valores = muestras.get(columna.tipo, muestras["texto"])
                fila[columna.nombre] = valores[indice]
        filas.append(fila)
    return filas


def _crear_banco_plantilla(
    servicio, proyecto_id: str, salida, plantilla: dict, variante_id: str
) -> None:
    """Banco preparado para plantillas de análisis/informe, sin datos.

    Elegir tabla (la salida) + pieza según variante; nada se ejecuta al
    crear y sin R la pieza de contraste queda en espera, con el enlace
    oficial de la última versión de R y «Comprobar R» (sin instalación
    automática). El resto de plantillas no fuerza banco.
    """
    base = plantilla["id"]
    pieza_tipo = None
    parametros: dict = {}
    if base == "gen-descriptivos-frecuencias":
        pieza_tipo = "frecuencias" if variante_id == "cuantos-de-cada-valor" else "descriptivos"
        parametros = (
            {"columna_valor": "media"} if pieza_tipo == "descriptivos" else {"columna": "grupo"}
        )
    elif base == "gen-estadistica-comparada":
        pieza_tipo = {
            "comparar-dos-grupos": "comparar_grupos",
            "dependen-dos-categorias": "contingencia",
            "se-relacionan-dos-cantidades": "correlacion",
            "cuanto-influye-una-en-otra": "regresion",
        }[variante_id]
        parametros = {
            "comparar_grupos": {"columna_valor": "media", "columna_grupo": "grupo"},
            "contingencia": {"columna_filas": "grupo", "columna_columnas": "cuantos"},
            "correlacion": {"columna_x": "total", "columna_y": "media"},
            "regresion": {"columna_respuesta": "media", "columnas_predictoras": ["total"]},
        }[pieza_tipo]
    elif base == "gen-hacer-grafico" and variante_id == "informe-en-texto":
        # «En texto» no deja una pieza Gráfico preparada: resume cifras.
        pieza_tipo = "agrupar_resumir"
        parametros = {
            "agrupar_campos": ["grupo"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        }
    elif base == "gen-hacer-grafico":
        pieza_tipo = "grafico"
        parametros = {
            "tipo_grafico": "barras",
            "columna_x": "grupo",
            "columna_y": "importe_total",
        }
    elif base in {"sec-informe-direccion", "sec-serie-temporal"}:
        pieza_tipo = "agrupar_resumir"
        parametros = {
            "agrupar_campos": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        }
    if pieza_tipo is None:
        return
    elegir = PiezaBanco(
        id=_nuevo_id(),
        proyecto_id=proyecto_id,
        tipo="elegir_tabla",
        nombre=salida.nombre,
        parametros={"salida_id": salida.id},
        x=40.0,
        y=40.0,
    )
    pieza = PiezaBanco(
        id=_nuevo_id(),
        proyecto_id=proyecto_id,
        tipo=pieza_tipo,
        nombre=banco_mod.pieza_catalogo(pieza_tipo)["titulo"],
        parametros=parametros,
        x=340.0,
        y=40.0,
    )
    cable = CableBanco(
        id=_nuevo_id(),
        proyecto_id=proyecto_id,
        origen_id=elegir.id,
        destino_id=pieza.id,
        puerto_origen="tabla",
        puerto_destino="tabla",
    )
    servicio.repo.guardar_banco(proyecto_id, [elegir, pieza], [cable])


def _marcar_cuarentena(parametros: dict, codigo: str) -> dict:
    """Marca código importado sin aprobar, por huella exacta SHA-256."""
    if not codigo or not codigo.strip():
        return parametros
    salida = dict(parametros)
    salida["codigo_importado_sin_aprobar"] = True
    salida["huella_codigo_importado"] = huella_codigo(codigo)
    salida["huellas_codigo_aprobadas"] = []
    return salida
