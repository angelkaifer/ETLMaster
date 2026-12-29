"""Piezas para declarar plantillas: fuente, paso, plantilla y ejemplo."""


def _fuente(clave, nombre, hueco, columnas):
    """Fuente-hueco de una plantilla: nombre esperado y columnas."""
    return {"clave": clave, "nombre": nombre, "hueco": hueco, "columnas": columnas}


def _paso(clave, accion, nombre, parametros, entradas):
    """Paso del flujo con las claves de sus entradas (fuente o paso)."""
    return {
        "clave": clave,
        "accion": accion,
        "nombre": nombre,
        "parametros": parametros,
        "entradas": entradas,
    }


def _plantilla(**datos):
    """Plantilla completa con valores por defecto de metadatos."""
    base = {
        "sector": "General",
        "tipos_negocio": [],
        "ritmo": "cuando lo necesites",
        "para_quien": "",
        "necesitas": "",
        "obtienes": "",
        "palabras_clave": [],
        "tarea_llano": "",
        "ejemplo_guiado": None,
        "informe": None,
        "entornos": [],
        # Plantillas sectoriales contextualizadas (registro de tareas):
        # preguntas simples y mapeo de columnas; vacíos en el resto.
        "preguntas": [],
        "mapeo_columnas": {},
        "contextualizada": False,
        "tarea_id": None,
        "patron": None,
    }
    base.update(datos)
    return base


def _ejemplo(entrada, salida):
    """Ejemplo guiado ficticio: qué entra y qué sale, sin datos reales.

    Solo se enseña en la tarjeta de la plantilla; no se carga nada ni
    se crea proyecto hasta que la persona pulsa «Usar esta plantilla».
    """
    return {"entrada": entrada, "salida": salida}


def _secundaria(
    id_,
    nombre,
    palabras,
    necesitas,
    obtienes,
    descripcion,
    que_no_hace,
    fuentes,
    pasos,
    salida,
    informe,
    ejemplo,
    para_quien="Para quien tiene este problema concreto, sea cual sea su sector.",
):
    """Plantilla secundaria con metadatos comunes de descubrimiento."""
    return _plantilla(
        id=id_,
        nombre=nombre,
        sector="General",
        tipos_negocio=["pyme", "autónomo", "gestoría", "administración"],
        ritmo="cuando lo necesites",
        para_quien=para_quien,
        necesitas=necesitas,
        obtienes=obtienes,
        descripcion=descripcion,
        que_no_hace=que_no_hace,
        palabras_clave=palabras,
        tarea_llano=nombre,
        ejemplo_guiado=_ejemplo(ejemplo[0], ejemplo[1]),
        fuentes=fuentes,
        pasos=pasos,
        salida={"nombre": salida, "entrada": pasos[-1]["clave"]},
        informe=informe,
    )


def _hueco(clave, nombre, columnas):
    """Hueco secundario: archivo del usuario, sin datos precargados."""
    cols = ", ".join(c for c, _ in columnas)
    return _fuente(
        clave, nombre, f"Suelta aquí tu archivo — CSV o Excel con {cols}. Aún sin cargar", columnas
    )


