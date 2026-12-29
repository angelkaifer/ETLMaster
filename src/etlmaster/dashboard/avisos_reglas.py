"""Regla de aviso: validación, silencio y frase en llano.

La frase se genera desde la regla validada, nunca es texto libre
que pueda mentir sobre lo vigilado.
"""

import math
from copy import deepcopy
from typing import Any

from etlmaster.dominio.validaciones import (
    validar_decimal,
    validar_en_opciones,
    validar_entero,
    validar_texto,
)

from .paneles import validar_receta

VERSION_REGLA = 1
# Memoria y vigilancia acotadas y
# declaradas; al llegar al límite se dice en llano y no se guarda a
# medias.
MAX_REGLAS_ACTIVAS_PROYECTO = 50
# Episodios resueltos, eventos del
# registro y resumenes se conservan 13 meses y
# se purgan al listar/evaluar; lo abierto no se purga nunca. El
# historico ensena como mucho esta cuenta de resueltos, eventos y
# resumenes (los mas recientes) y lo declara con la cuenta total;
# lo abierto va siempre entero, sin corte silencioso.
RETENCION_HISTORICO_MESES = 13
MAX_HISTORICO_MOSTRADO = 500
# Sin 8 ventanas cerradas no hay
# histórico para proponer y se dice por qué, sin inventar umbral.
MIN_VENTANAS_PROPUESTA = 8
PERSISTENCIA_MINIMA = 1
PERSISTENCIA_MAXIMA = 31

ROLES_ALERTABLES = (
    "indicador_medida",
    "indicador_media",
    "indicador_maximo",
    "indicador_registros",
    "indicador_booleana",
    "indicador_distintos",
)
GRANULARIDADES_VENTANA = ("dia", "semana", "mes", "ano", "total")
COMPARADORES = ("menor", "menor_igual", "mayor", "mayor_igual")
TIPOS_CONDICION = ("umbral", "variacion", "fuente", "ausencia")
URGENCIAS = ("urgente", "menor")
ESTADOS = ("activa", "pausada")

# Marcador que viaja en el payload en lugar del valor personal del
# recorte: la regla guarda el recorte necesario para calcular
# en su app, pero el valor no sale en frase, respuesta ni registro.
VALOR_PERSONAL_OCULTO = "(dato personal oculto)"

_CLAVES_REGLA = {
    "version", "panel_id", "pieza_id", "salida_id", "titulo_cifra",
    "receta", "recorte", "ventana", "condicion", "urgencia",
    "urgencia_elegida", "estado", "silencio",
}
_CLAVES_CONDICION = {
    "tipo", "comparador", "umbral", "unidad", "persistencia", "fuentes",
    "columna_entidad", "entidad_valor", "umbral_importancia",
    "periodos_ausencia",
}
_CLAVES_FILTRO = {"columna", "valores", "excluir", "desde", "hasta"}
_CLAVES_CRUCE = {"columna", "valor", "valores", "excluir", "pieza_id",
                 "etiqueta"}


def _error(texto: str) -> ValueError:
    return ValueError(texto)


def _id_opcional(valor: Any, campo: str) -> str | None:
    if valor is None:
        return None
    texto = validar_texto(valor, campo, maximo=200)
    if any(ord(caracter) < 32 for caracter in texto):
        raise _error(f"«{campo}» no se reconoce.")
    return texto


def _validar_filtro(filtro: Any) -> dict[str, Any]:
    """Un filtro del recorte congelado, como lo recorta el panel."""
    if not isinstance(filtro, dict) or set(filtro) - _CLAVES_FILTRO:
        raise _error("Un filtro del recorte del aviso no se entiende.")
    columna = validar_texto(filtro.get("columna"), "columna del recorte",
                            maximo=200)
    tiene_valores = filtro.get("valores") is not None
    tiene_rango = filtro.get("desde") is not None or filtro.get("hasta") is not None
    if tiene_valores == tiene_rango:
        raise _error(
            f"El recorte por «{columna}» tiene que decir qué valores "
            "entran o entre qué cifras, una de las dos cosas.")
    if tiene_valores:
        valores = filtro["valores"]
        if not isinstance(valores, list) or not 1 <= len(valores) <= 200:
            raise _error(
                f"El recorte por «{columna}» admite de 1 a 200 valores.")
        limpios: list[Any] = []
        for valor in valores:
            if isinstance(valor, bool) or not isinstance(valor, str | int | float):
                raise _error(
                    f"Un valor del recorte por «{columna}» no se entiende.")
            if isinstance(valor, float) and not math.isfinite(valor):
                raise _error(
                    f"Un valor del recorte por «{columna}» no es una cifra usable.")
            if isinstance(valor, str) and (not valor or len(valor) > 500):
                raise _error(
                    f"Un valor del recorte por «{columna}» no se entiende.")
            if valor not in limpios:
                limpios.append(valor)
        limpio: dict[str, Any] = {"columna": columna, "valores": limpios}
        if filtro.get("excluir"):
            if not isinstance(filtro["excluir"], bool):
                raise _error("«El resto» del recorte tiene que ser sí o no.")
            limpio["excluir"] = True
        return limpio
    desde = filtro.get("desde")
    hasta = filtro.get("hasta")
    limpio = {"columna": columna}
    if desde is not None:
        limpio["desde"] = validar_decimal(desde, f"desde de «{columna}»")
    if hasta is not None:
        limpio["hasta"] = validar_decimal(hasta, f"hasta de «{columna}»")
    if "desde" in limpio and "hasta" in limpio and limpio["desde"] > limpio["hasta"]:
        raise _error(
            f"El recorte por «{columna}» va de {limpio['desde']} a "
            f"{limpio['hasta']}: el desde no puede ser mayor que el hasta.")
    return limpio


def _validar_cruce(cruce: Any) -> dict[str, Any] | None:
    """El cruce pulsado en el panel, congelado como recorte.

    Llega con la forma de la interacción del panel (columna y
    valor/valores, «el resto» si excluye, pieza de origen si la
    hay) y queda guardado como cruce, declarado en la frase y
    calculado como un filtro más; no se pierde ni se disfraza de
    filtro de barra. La etiqueta de pantalla no se
    guarda: la frase sale de columna y valores, sin texto libre
    que pueda filtrar un dato personal.
    """
    if cruce is None:
        return None
    if not isinstance(cruce, dict) or set(cruce) - _CLAVES_CRUCE:
        raise _error(
            "El cruce del recorte no se entiende: tiene que decir la "
            "columna pulsada y el valor o valores elegidos (por "
            "ejemplo, cruce con columna «provincia» y valor "
            "«Sevilla»), o quitar el cruce y dejar solo filtros.")
    valores = cruce.get("valores")
    if valores is None and cruce.get("valor") is not None:
        valores = [cruce["valor"]]
    if valores is None:
        raise _error(
            "El cruce del recorte tiene que decir qué valor se pulsó "
            "en su columna, o quitar el cruce y dejar solo filtros.")
    limpio = _validar_filtro({
        "columna": cruce.get("columna"),
        "valores": valores,
        **({"excluir": cruce["excluir"]} if "excluir" in cruce else {}),
    })
    if cruce.get("pieza_id") is not None:
        limpio["pieza_id"] = _id_opcional(
            cruce.get("pieza_id"), "pieza del cruce")
    return limpio


def filtros_efectivos_recorte(regla: dict[str, Any]) -> list[dict[str, Any]]:
    """Filtros que de verdad recortan la cifra: barra + cruce fijo."""
    recorte = regla.get("recorte") or {}
    filtros = [deepcopy(f) for f in recorte.get("filtros") or []]
    cruce = recorte.get("cruce")
    if cruce:
        filtros.append({
            "columna": cruce["columna"],
            "valores": deepcopy(cruce["valores"]),
            **({"excluir": True} if cruce.get("excluir") else {}),
        })
    return filtros


def _validar_ausencia(condicion: dict[str, Any],
                      receta: dict[str, Any] | None) -> dict[str, Any]:
    """Cuarta familia: entidad que deja de tener actividad.

    Importante lo define la persona con un umbral sobre la cifra de
    la receta por ventana; sin entidad concreta ese umbral es
    obligatorio, porque «importante» sin cifra sería la app
    decidiendo por ella y spam asegurado.
    """
    if any(condicion.get(clave) is not None
           for clave in ("comparador", "umbral", "unidad", "persistencia",
                         "fuentes")):
        raise _error(
            "El aviso de entidad que deja de tener actividad no lleva "
            "comparación ni cifra de bajada o subida: lleva columna de "
            "entidad, "
            "importancia y periodos de ausencia.")
    columna = validar_texto(
        condicion.get("columna_entidad"), "columna de entidad", maximo=200)
    entidad = condicion.get("entidad_valor")
    if entidad is not None and (
            isinstance(entidad, bool)
            or not isinstance(entidad, str | int | float)
            or (isinstance(entidad, str) and (not entidad.strip() or len(entidad) > 500))
            or (isinstance(entidad, float) and not math.isfinite(entidad))):
        raise _error("La entidad concreta del aviso no se entiende.")
    if isinstance(entidad, str):
        entidad = entidad.strip()
    importancia_cruda = condicion.get("umbral_importancia")
    importancia = None
    if importancia_cruda is not None:
        try:
            importancia = validar_decimal(
                importancia_cruda, "importancia del aviso")
        except (TypeError, ValueError):
            raise _error(
                "Pon la cifra de importancia: tiene que ser una "
                "cifra, por ejemplo 100 o 100,50. Sin esa cifra no "
                "se puede guardar el aviso.") from None
        if importancia <= 0:
            raise _error(
                "La importancia tiene que ser mayor que cero: es la "
                "cifra por periodo a partir de la que una entidad "
                "cuenta como importante.")
    if entidad is None and importancia is None:
        raise _error(
            "«Importante» lo defines tú con una cifra: pon a partir de "
            "qué cifra por periodo una entidad cuenta como importante, "
            "o elige una entidad concreta.")
    periodos_crudo = condicion.get("periodos_ausencia", 1)
    try:
        periodos = validar_entero(
            periodos_crudo, "periodos de ausencia",
            minimo=PERSISTENCIA_MINIMA, maximo=PERSISTENCIA_MAXIMA)
    except (TypeError, ValueError):
        raise _error(
            "«Durante cuántos periodos sin actividad» tiene que ser un "
            f"número entero de {PERSISTENCIA_MINIMA} a "
            f"{PERSISTENCIA_MAXIMA}: escribe por ejemplo 1 o 2.") from None
    rol = (receta or {}).get("rol")
    agregacion = (receta or {}).get("agregacion")
    if rol == "indicador_registros":
        agregacion = agregacion or "conteo"
    if rol not in ("indicador_medida", "indicador_registros") \
            or agregacion not in ("suma", "conteo"):
        raise _error(
            "La actividad de una entidad se mide sumando una medida o "
            "contando filas: elige una de esas dos cifras para el aviso "
            "de ausencia.")
    return {
        "tipo": "ausencia",
        "columna_entidad": columna,
        "entidad_valor": entidad,
        "umbral_importancia": importancia,
        "periodos_ausencia": periodos,
    }


def _validar_condicion(condicion: Any, formato: str | None,
                       receta: dict[str, Any] | None = None) -> dict[str, Any]:
    if not isinstance(condicion, dict) or set(condicion) - _CLAVES_CONDICION:
        raise _error("La condición del aviso no se entiende.")
    tipo = condicion.get("tipo")
    if tipo not in TIPOS_CONDICION:
        # Lo que no es v1 se declara, no se guarda a medias.
        raise _error(
            "Ese tipo de aviso todavía no existe: de momento se puede "
            "avisar si una cifra baja o sube de una cantidad, si varía "
            "frente al periodo anterior, si la fuente deja de "
            "actualizar o si una entidad importante deja de tener "
            "actividad. Combinar varias cifras, escribir una fórmula "
            "o demás condiciones pendientes aún no se puede; no se ha "
            "guardado nada.")
    if tipo == "fuente":
        if any(condicion.get(clave) is not None
               for clave in ("comparador", "umbral", "unidad", "persistencia")):
            raise _error(
                "El aviso de fuente que deja de actualizar no lleva "
                "cifra: vigila la cadencia declarada de la fuente.")
        fuentes = condicion.get("fuentes") or []
        if not isinstance(fuentes, list) or len(fuentes) > 20 or any(
                not isinstance(nombre, str) or not nombre.strip()
                or len(nombre) > 200 for nombre in fuentes):
            raise _error("Las fuentes del aviso no se entienden.")
        return {"tipo": "fuente", "fuentes": [n.strip() for n in fuentes]}
    if tipo == "ausencia":
        return _validar_ausencia(condicion, receta)
    comparador = validar_en_opciones(
        condicion.get("comparador"), "comparador del aviso", COMPARADORES)
    persistencia = condicion.get("persistencia", 1)
    try:
        persistencia = validar_entero(
            persistencia, "persistencia del aviso",
            minimo=PERSISTENCIA_MINIMA, maximo=PERSISTENCIA_MAXIMA)
    except (TypeError, ValueError):
        raise _error(
            "«Durante cuántos seguidos» tiene que ser un número entero "
            f"de {PERSISTENCIA_MINIMA} a {PERSISTENCIA_MAXIMA}: "
            "escribe por ejemplo 1 o 2.") from None
    umbral_crudo = condicion.get("umbral")
    try:
        umbral = validar_decimal(umbral_crudo, "cifra del aviso")
    except (TypeError, ValueError):
        raise _error(
            "Pon la cifra a partir de la que quieres que avise: "
            "tiene que ser una cifra, por ejemplo 100 o 100,50. "
            "Sin esa cifra no hay aviso que guardar.") from None
    if umbral <= 0:
        raise _error(
            "La cifra del aviso tiene que ser mayor que cero: con "
            f"{formatear_cifra(umbral, formato or 'numero')} no se "
            "puede vigilar una bajada ni una subida que importe. Pon "
            "la cifra a partir de la que quieres que avise.")
    if tipo == "umbral":
        if condicion.get("unidad") not in (None, "cifra"):
            raise _error(
                "Esa cifra va en la cantidad misma, no en "
                "porcentaje: para porcentaje usa la variación frente "
                "al periodo anterior.")
        if formato == "porcentaje" and umbral > 100:
            raise _error(
                "La cifra vigilada es un porcentaje entre 0 y 100: "
                f"una cifra de {formatear_cifra(umbral, 'porcentaje')} "
                "nunca se cruzaría. Pon una cifra entre 0 y 100.")
        return {
            "tipo": "umbral", "comparador": comparador,
            "umbral": umbral, "unidad": "cifra",
            "persistencia": persistencia,
        }
    unidad = condicion.get("unidad", "porcentaje")
    if unidad not in ("porcentaje", "cifra"):
        raise _error(
            "La variación se puede pedir en porcentaje o en cifra: "
            "elige una de las dos.")
    if (unidad == "porcentaje" and comparador in ("menor", "menor_igual")
            and umbral > 100):
        raise _error(
            "Una cifra no puede bajar más de un 100 % frente al "
            f"periodo anterior: {formatear_cifra(umbral, 'porcentaje')} "
            "no tiene sentido. Pon una bajada de hasta el 100 %.")
    return {
        "tipo": "variacion", "comparador": comparador,
        "umbral": umbral, "unidad": unidad,
        "persistencia": persistencia,
    }


def _validar_hora_silencio(valor: Any, campo: str) -> str:
    texto = valor.strip() if isinstance(valor, str) else ""
    partes = texto.split(":")
    if len(partes) != 2 or not all(
            len(parte) == 2 and parte.isdigit() for parte in partes):
        raise _error(
            f"La hora de {campo} del silencio tiene que ser una hora "
            "como 22:00: escríbela con dos cifras, dos puntos y "
            "dos cifras.")
    hora, minuto = int(partes[0]), int(partes[1])
    if hora > 23 or minuto > 59:
        raise _error(
            f"La hora de {campo} del silencio tiene que ser una hora "
            "del día como 22:00, entre 00:00 y 23:59.")
    return f"{hora:02d}:{minuto:02d}"


def validar_silencio(valor: Any) -> dict[str, Any] | None:
    """Horas de silencio elegidas en el editor.

    ``None`` es «sin silencio» elegido o regla anterior al editor:
    no se inventa una preferencia que la persona no marcó. En
    la preferencia es del proyecto (editor y centro, misma
    verdad) y ordena el chip sin esconder el centro.
    """
    if valor is None:
        return None
    if not isinstance(valor, dict) or set(valor) - {"desde", "hasta"}:
        raise _error(
            "El silencio tiene que decir desde qué hora hasta qué "
            "hora, o quitarse con «sin silencio».")
    desde = _validar_hora_silencio(valor.get("desde"), "inicio")
    hasta = _validar_hora_silencio(valor.get("hasta"), "fin")
    if desde == hasta:
        raise _error(
            "El silencio no puede empezar y terminar a la misma "
            f"hora ({desde}): elige dos horas distintas o marca "
            "«sin silencio».")
    return {"desde": desde, "hasta": hasta}


def texto_silencio(silencio: dict[str, Any] | None) -> str:
    """El silencio en llano, con su «salvo urgente»."""
    if not silencio:
        return ("Sin silencio: lo menor agrupado y lo urgente se "
                "verán al entrar a cualquier hora.")
    return (
        f"Silencio de {silencio['desde']} a {silencio['hasta']} "
        "(hora de España): en esas horas lo menor no subirá al "
        "aviso de la barra ni se anunciará al entrar, salvo lo "
        "urgente, que se verá siempre. El centro de avisos enseña "
        "todo al abrirlo: silenciar no es esconder.")


# Silencio de la muestra elegida: propuesta por defecto del proyecto
# hasta que la persona elige otro o «sin silencio». No se
# aplica a una regla suelta: ordena el chip del proyecto entero.
SILENCIO_DEFECTO = {"desde": "22:00", "hasta": "08:00"}


def _minutos_hora(texto: str) -> int:
    hora, minuto = texto.split(":")
    return int(hora) * 60 + int(minuto)


def en_silencio(silencio: dict[str, Any] | None, hora_madrid: str) -> bool:
    """Si una hora de Madrid (HH:MM) cae en el silencio.

    El tramo puede cruzar medianoche (22:00-08:00). El inicio
    entra y el fin no: a las 08:00 en punto el silencio ya ha
    terminado y lo menor acumulado llega agrupado. Sin
    silencio elegido nunca hay silencio.
    """
    if not silencio:
        return False
    desde = _minutos_hora(silencio["desde"])
    hasta = _minutos_hora(silencio["hasta"])
    ahora = _minutos_hora(hora_madrid)
    if desde < hasta:
        return desde <= ahora < hasta
    return ahora >= desde or ahora < hasta


def validar_regla(valor: Any) -> dict[str, Any]:
    """Valida y normaliza una regla de aviso en el borde.

    Args:
        valor: regla tal cual llega de la interfaz o de la base.

    Returns:
        Regla normalizada con su recorte entero declarado.

    Raises:
        ValueError: en lenguaje llano si algo no encaja; no se
            guarda nada a medias.
    """
    if not isinstance(valor, dict):
        raise _error("La regla de aviso tiene que venir como un aviso con su cifra y su condición.")
    sobran = set(valor) - _CLAVES_REGLA
    if sobran:
        raise _error(
            "La regla de aviso trae datos que no se entienden: "
            + ", ".join(sorted(sobran)) + ".")
    version = valor.get("version", VERSION_REGLA)
    if type(version) is not int or version != VERSION_REGLA:
        raise _error(
            "Esta regla de aviso viene de una versión que esta copia "
            "no sabe vigilar.")
    salida_id = validar_texto(valor.get("salida_id"), "salida del aviso",
                              maximo=200)
    condicion_cruda = valor.get("condicion")
    tipo = condicion_cruda.get("tipo") if isinstance(condicion_cruda, dict) else None
    receta_cruda = valor.get("receta")
    receta: dict[str, Any] | None = None
    formato: str | None = None
    if tipo == "fuente":
        if receta_cruda:
            raise _error(
                "El aviso de fuente vigila la llegada de los datos, "
                "no una cifra: no lleva receta de indicador.")
    else:
        if not isinstance(receta_cruda, dict) or not receta_cruda:
            raise _error(
                "El aviso tiene que decir qué cifra vigila: elige un "
                "indicador de la salida.")
        receta = validar_receta(receta_cruda)
        if receta["rol"] not in ROLES_ALERTABLES:
            raise _error(
                "Esa pieza todavía no puede vigilarse con un aviso: "
                "de momento se vigilan indicadores (una cifra). "
                "Elige un indicador de la salida.")
        if receta.get("salida_id") and receta["salida_id"] != salida_id:
            raise _error(
                "La cifra del aviso es de otra salida distinta de la "
                "declarada: el recorte tiene que ser de una sola salida.")
        receta["salida_id"] = salida_id
        rol = receta["rol"]
        if rol in ("indicador_medida", "indicador_media", "indicador_maximo") \
                and not receta.get("medida"):
            raise _error("El aviso tiene que decir qué medida vigila.")
        if rol in ("indicador_booleana", "indicador_distintos") \
                and not receta.get("columna"):
            raise _error("El aviso tiene que decir qué columna vigila.")
        formato = receta.get("formato")
        if rol == "indicador_booleana":
            formato = "porcentaje"
    recorte_crudo = valor.get("recorte") or {}
    if not isinstance(recorte_crudo, dict) \
            or set(recorte_crudo) - {"filtros", "cruce"}:
        raise _error(
            "El recorte del aviso no se entiende: puede llevar "
            "filtros (columna y valores o rango) y el cruce pulsado "
            "en el panel (columna y valor elegido), nada más.")
    filtros_crudos = recorte_crudo.get("filtros") or []
    if not isinstance(filtros_crudos, list) or len(filtros_crudos) > 12:
        raise _error("El recorte del aviso admite hasta 12 filtros.")
    filtros = [_validar_filtro(filtro) for filtro in filtros_crudos]
    cruce = _validar_cruce(recorte_crudo.get("cruce"))
    columnas_filtro = [filtro["columna"] for filtro in filtros]
    if len(set(columnas_filtro)) != len(columnas_filtro):
        raise _error("El recorte del aviso repite una columna: deja un filtro por columna.")
    if tipo == "fuente" and (filtros or cruce):
        raise _error(
            "El aviso de fuente vigila la llegada de los datos de la "
            "salida entera, sin recorte de filas.")
    ventana_cruda = valor.get("ventana") or {}
    if not isinstance(ventana_cruda, dict) or set(ventana_cruda) - {"granularidad"}:
        raise _error("No se entiende cada cuánto se mira el aviso.")
    granularidad = ventana_cruda.get("granularidad", "total")
    if granularidad not in GRANULARIDADES_VENTANA:
        raise _error(
            "Cada cuánto se mira el aviso tiene que ser cada día, "
            "cada semana, cada mes, cada año o la cifra total.")
    condicion = _validar_condicion(condicion_cruda, formato, receta)
    if tipo == "fuente":
        granularidad = "total"
    if tipo == "ausencia" and granularidad == "total":
        raise _error(
            "La ausencia se cuenta por periodos: elige cada día, cada "
            "semana, cada mes o cada año; sobre la cifra total no hay "
            "periodos sin actividad que contar.")
    if tipo == "ausencia" and condicion.get("entidad_valor") is not None \
            and condicion["columna_entidad"] in (
                columnas_filtro + ([cruce["columna"]] if cruce else [])):
        raise _error(
            "El recorte repite la columna de la entidad concreta: la "
            "entidad ya dice a quién se vigila; quita ese filtro del "
            "recorte.")
    if tipo == "variacion" and granularidad == "total":
        raise _error(
            "La variación frente al periodo anterior se mira por "
            "periodos: elige cada día, cada semana, cada mes o cada "
            "año.")
    if condicion.get("persistencia", 1) > 1 and granularidad == "total":
        raise _error(
            "«Durante varios seguidos» se mira por periodos: elige "
            "cada día, cada semana, cada mes o cada año; sobre la "
            "cifra "
            "total no hay seguidos que contar.")
    urgencia_cruda = valor.get("urgencia")
    urgencia_elegida = urgencia_cruda is not None
    if urgencia_cruda is None:
        # Propuesta por defecto declarada: menor,
        # salvo que la persona lo marque urgente; nunca se deduce
        # en silencio de la cifra.
        urgencia = "menor"
    else:
        urgencia = validar_en_opciones(
            urgencia_cruda, "urgencia del aviso", URGENCIAS)
    estado = valor.get("estado", "activa")
    estado = validar_en_opciones(estado, "estado del aviso", ESTADOS)
    titulo = valor.get("titulo_cifra")
    if titulo is not None:
        titulo = validar_texto(titulo, "nombre de la cifra", maximo=200)
    return {
        "version": VERSION_REGLA,
        "panel_id": _id_opcional(valor.get("panel_id"), "panel de origen"),
        "pieza_id": _id_opcional(valor.get("pieza_id"), "pieza de origen"),
        "salida_id": salida_id,
        "titulo_cifra": titulo,
        "receta": receta,
        # Sin cruce no viaja la clave: las reglas guardadas antes
        # se leen tal cual; con cruce queda guardado como cruce.
        "recorte": {"filtros": filtros,
                    **({"cruce": cruce} if cruce else {})},
        "ventana": {"granularidad": granularidad},
        "condicion": condicion,
        "urgencia": urgencia,
        "urgencia_elegida": bool(
            valor.get("urgencia_elegida", urgencia_elegida)),
        "estado": estado,
        "silencio": validar_silencio(valor.get("silencio")),
    }


def _clave_valor_recorte(valor: Any) -> tuple[str, str]:
    return (type(valor).__name__, repr(valor))


def _recorte_canonico(regla: dict[str, Any]) -> list[dict[str, Any]]:
    """Recorte efectivo canónico para comparar duplicadas.

    La misma vigilancia llegada como filtro o como cruce, o con los
    valores en otro orden, es la misma regla: el núcleo compara el
    recorte que de verdad recorta, no su forma de llegada. Misma
    columna por dos vías se fusiona por su efecto (incluir ∩
    incluir, excluir ∪ excluir, incluir − excluir); un rango junto
    a valores se queda como filtro aparte ordenado.
    """
    por_columna: dict[str, dict[str, Any]] = {}
    rangos: list[dict[str, Any]] = []
    for filtro in filtros_efectivos_recorte(regla):
        columna = str(filtro["columna"])
        if filtro.get("valores") is None:
            rangos.append({
                "columna": columna,
                **({"desde": filtro["desde"]} if "desde" in filtro else {}),
                **({"hasta": filtro["hasta"]} if "hasta" in filtro else {}),
            })
            continue
        valores = list(filtro["valores"])
        actual = por_columna.get(columna)
        if actual is None:
            por_columna[columna] = {
                "valores": valores, "excluir": bool(filtro.get("excluir"))}
            continue
        if actual["excluir"] == bool(filtro.get("excluir")):
            if actual["excluir"]:
                for valor in valores:
                    if valor not in actual["valores"]:
                        actual["valores"].append(valor)
            else:
                actual["valores"] = [
                    v for v in actual["valores"] if v in valores]
        elif actual["excluir"]:
            # Incluir menos lo excluido antes.
            por_columna[columna] = {
                "valores": [v for v in valores
                            if v not in actual["valores"]],
                "excluir": False}
        else:
            actual["valores"] = [
                v for v in actual["valores"] if v not in valores]
    canonico: list[dict[str, Any]] = []
    for columna in sorted(por_columna):
        entrada = por_columna[columna]
        canonico.append({
            "columna": columna,
            "valores": sorted(entrada["valores"], key=_clave_valor_recorte),
            **({"excluir": True} if entrada["excluir"] else {}),
        })
    canonico.extend(sorted(
        rangos,
        key=lambda r: (r["columna"], r.get("desde") is None,
                       r.get("desde") or 0, r.get("hasta") is None,
                       r.get("hasta") or 0)))
    return canonico


def nucleo_regla(regla: dict[str, Any]) -> dict[str, Any]:
    """Lo que hace a dos reglas la misma: cifra, recorte y condición.

    Panel, pieza, título, urgencia y estado no distinguen: crear la
    misma vigilancia dos veces es duplicada aunque nazca de otra
    pieza, ni aunque el recorte llegue como cruce en
    vez de filtro o con los valores en otro orden.
    """
    receta = deepcopy(regla.get("receta") or {})
    receta.pop("comparacion", None)
    receta.pop("titulo_manual", None)
    condicion = deepcopy(regla.get("condicion") or {})
    if condicion.get("fuentes"):
        condicion["fuentes"] = sorted(condicion["fuentes"])
    return {
        "salida_id": regla.get("salida_id"),
        "receta": receta,
        "recorte": _recorte_canonico(regla),
        "ventana": deepcopy(regla.get("ventana") or {"granularidad": "total"}),
        "condicion": condicion,
    }


def formatear_cifra(valor: float, formato: str) -> str:
    """Cifra en llano español con su formato: «29,50 €», «20 %»."""
    numero = float(valor)
    if numero == int(numero) and abs(numero) < 1e15:
        texto = f"{int(numero):,}".replace(",", ".")
    else:
        texto = f"{numero:,.2f}"
        texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
        texto = texto.rstrip("0").rstrip(",")
    if formato == "moneda":
        return f"{texto} €"
    if formato == "porcentaje":
        return f"{texto} %"
    return texto


def _nombre_llano_columna(nombre: str) -> str:
    from etlmaster.dashboard.arranque import nombre_llano_columna

    return nombre_llano_columna(nombre)


def nombre_cifra(regla: dict[str, Any]) -> str:
    """Cómo se nombra la cifra vigilada en la frase, con artículo."""
    titulo = regla.get("titulo_cifra")
    if titulo:
        return str(titulo)
    receta = regla.get("receta") or {}
    rol = receta.get("rol")
    if rol == "indicador_registros":
        return "el número de filas"
    if rol == "indicador_booleana":
        return (f"el porcentaje de filas con "
                f"{_nombre_llano_columna(str(receta.get('columna')))} en sí")
    if rol == "indicador_distintos":
        return (f"el número de valores distintos de "
                f"{_nombre_llano_columna(str(receta.get('columna')))}")
    medida = _nombre_llano_columna(str(receta.get("medida") or "cifra"))
    agregacion = receta.get("agregacion") or {
        "indicador_media": "media", "indicador_maximo": "maximo",
    }.get(str(rol), "suma")
    return {
        "suma": f"la suma de {medida}",
        "media": f"la media de {medida}",
        "porcentaje": f"la media de {medida}",
        "conteo": f"las filas con valor de {medida}",
        "maximo": f"el mayor {medida}",
        "minimo": f"el menor {medida}",
    }.get(str(agregacion), f"la suma de {medida}")


def formato_cifra(regla: dict[str, Any]) -> str:
    receta = regla.get("receta") or {}
    if receta.get("rol") == "indicador_booleana":
        return "porcentaje"
    if receta.get("agregacion") == "conteo" \
            or receta.get("rol") in ("indicador_registros", "indicador_distintos"):
        return "numero"
    return str(receta.get("formato") or "numero")


_SUSTANTIVO_PERSONAL = {
    "cliente": "un cliente",
    "persona": "una persona",
    "empleado": "un empleado",
    "trabajador": "un trabajador",
    "paciente": "un paciente",
    "alumno": "un alumno",
    "socio": "un socio",
    "proveedor": "un proveedor",
    "contacto": "un contacto",
}


def _sustantivo_personal(columna: str) -> str:
    primera = columna.replace("-", "_").split("_")[0].lower()
    return _SUSTANTIVO_PERSONAL.get(primera, "un valor")


def texto_recorte(regla: dict[str, Any], personales: set[str]) -> str:
    """El recorte declarado en llano, sin valores personales."""
    partes: list[str] = []
    for filtro in (regla.get("recorte") or {}).get("filtros") or []:
        columna = str(filtro["columna"])
        if columna in personales:
            # «El resto» también en personal: la frase no puede
            # decir el recorte contrario al guardado.
            if filtro.get("excluir"):
                partes.append(
                    f"sin {columna} = {_sustantivo_personal(columna)} "
                    f"{VALOR_PERSONAL_OCULTO} (el resto)")
            else:
                partes.append(
                    f"con {columna} = {_sustantivo_personal(columna)} "
                    f"{VALOR_PERSONAL_OCULTO}")
        elif filtro.get("valores") is not None:
            valores = ", ".join(str(v) for v in filtro["valores"])
            if filtro.get("excluir"):
                partes.append(f"sin {columna} = {valores} (el resto)")
            elif len(filtro["valores"]) == 1:
                partes.append(f"con {columna} = {valores}")
            else:
                partes.append(f"con {columna} en {valores}")
        else:
            desde, hasta = filtro.get("desde"), filtro.get("hasta")
            if desde is not None and hasta is not None:
                partes.append(
                    f"con {columna} de {formatear_cifra(desde, 'numero')} "
                    f"a {formatear_cifra(hasta, 'numero')}")
            elif desde is not None:
                partes.append(
                    f"con {columna} desde {formatear_cifra(desde, 'numero')}")
            else:
                partes.append(
                    f"con {columna} hasta {formatear_cifra(hasta, 'numero')}")
    cruce = (regla.get("recorte") or {}).get("cruce")
    if cruce:
        columna = str(cruce["columna"])
        if columna in personales:
            if cruce.get("excluir"):
                partes.append(
                    f"con el cruce sin {columna} = "
                    f"{_sustantivo_personal(columna)} "
                    f"{VALOR_PERSONAL_OCULTO} (el resto)")
            else:
                partes.append(
                    f"con el cruce {columna} = "
                    f"{_sustantivo_personal(columna)} {VALOR_PERSONAL_OCULTO}")
        else:
            valores = ", ".join(str(v) for v in cruce["valores"])
            if cruce.get("excluir"):
                partes.append(
                    f"con el cruce sin {columna} = {valores} (el resto)")
            elif len(cruce["valores"]) == 1:
                partes.append(f"con el cruce {columna} = {valores}")
            else:
                partes.append(f"con el cruce {columna} en {valores}")
    return ", ".join(partes)


_VENTANA_TEXTO = {
    "dia": "cada día",
    "semana": "cada semana",
    "mes": "cada mes",
    "ano": "cada año",
    "total": "en total",
}
_VENTANA_SINGULAR = {
    "dia": "día", "semana": "semana", "mes": "mes", "ano": "año",
}
_VENTANA_PLURAL = {
    "dia": "días", "semana": "semanas", "mes": "meses", "ano": "años",
}
# Concordancia: «en una semana», no «en un semana».
# Toda frase que anteponga artículo a la ventana sale de aquí.
_VENTANA_INDEFINIDO = {
    "dia": "un día", "semana": "una semana", "mes": "un mes",
    "ano": "un año",
}
# Concordancia: «2 semanas seguidas», no «seguidos».
_VENTANA_SEGUIDOS = {
    "dia": "seguidos", "semana": "seguidas", "mes": "seguidos",
    "ano": "seguidos",
}
_VENTANA_CERRADOS = {
    "dia": "cerrados", "semana": "cerradas", "mes": "cerrados",
    "ano": "cerrados",
}
_VENTANA_SEGUIDO = {
    "dia": "seguido", "semana": "seguida", "mes": "seguido",
    "ano": "seguido",
}
_VENTANA_CERRADO = {
    "dia": "cerrado", "semana": "cerrada", "mes": "cerrado",
    "ano": "cerrado",
}


def _texto_ventanas_seguidas(cantidad: int, granularidad: str) -> str:
    """«1 día seguido» / «1 semana seguida» / «3 días seguidos».

    Una sola concordancia para toda la redacción de persistencia
    (frase y previas): con 1 nunca sale el plural.
    """
    if cantidad == 1:
        return (f"1 {_VENTANA_SINGULAR[granularidad]} "
                f"{_VENTANA_SEGUIDO[granularidad]}")
    return (f"{cantidad} {_VENTANA_PLURAL[granularidad]} "
            f"{_VENTANA_SEGUIDOS[granularidad]}")


def _texto_ventanas_cerradas(cantidad: int, granularidad: str) -> str:
    """«1 semana cerrada» / «2 semanas cerradas» / «2 meses cerrados»."""
    if cantidad == 1:
        return (f"1 {_VENTANA_SINGULAR[granularidad]} "
                f"{_VENTANA_CERRADO[granularidad]}")
    return (f"{cantidad} {_VENTANA_PLURAL[granularidad]} "
            f"{_VENTANA_CERRADOS[granularidad]}")
# «el último día» / «la última semana»: sin decir «ventana» en lo
# visible.
_ULTIMO_PERIODO = {
    "dia": "el último día", "semana": "la última semana",
    "mes": "el último mes", "ano": "el último año",
    "total": "el último periodo",
}
_ULTIMOS_PERIODOS = {
    "dia": "los últimos", "semana": "las últimas",
    "mes": "los últimos", "ano": "los últimos",
    "total": "los últimos",
}
_PERIODO_ANTERIOR = {
    "dia": "frente al día anterior",
    "semana": "frente a la semana anterior",
    "mes": "frente al mes anterior",
    "ano": "frente al año anterior",
}


def frase_regla(
    regla: dict[str, Any],
    personales: set[str] | None = None,
    nombre_salida: str | None = None,
) -> str:
    """La frase llana generada desde la regla validada.

    Nombra cifra, recorte, comparador con su borde exacto, umbral
    con su formato y persistencia si la hay; ninguna parte puede
    decir algo que la regla no diga.
    """
    personales = personales or set()
    condicion = regla["condicion"]
    if condicion["tipo"] == "fuente":
        fuentes = condicion.get("fuentes") or []
        if len(fuentes) == 1:
            sujeto = f"la fuente «{fuentes[0]}»"
        elif fuentes:
            sujeto = "alguna de las fuentes " + ", ".join(
                f"«{nombre}»" for nombre in fuentes)
        else:
            sujeto = "la fuente"
        de_salida = f" de «{nombre_salida}»" if nombre_salida else ""
        return (
            f"Avísame si {sujeto}{de_salida} deja de actualizar "
            "según su cadencia declarada.")
    if condicion["tipo"] == "ausencia":
        columna = str(condicion["columna_entidad"])
        granularidad_a = regla["ventana"]["granularidad"]
        periodos = int(condicion["periodos_ausencia"])
        recorte_a = texto_recorte(regla, personales)
        coletilla = f", {recorte_a}," if recorte_a else ""
        cuando = (
            f"durante {_texto_ventanas_seguidas(periodos, granularidad_a)}"
            if periodos > 1 else f"durante 1 {_VENTANA_SINGULAR[granularidad_a]}")
        if condicion.get("entidad_valor") is not None:
            if columna in personales:
                sujeto = (f"{_sustantivo_personal(columna)} "
                          f"{VALOR_PERSONAL_OCULTO}")
            else:
                sujeto = f"{_nombre_llano_columna(columna)} = {condicion['entidad_valor']}"
            importancia = ""
            if condicion.get("umbral_importancia") is not None:
                importancia = (
                    f" (importante: {nombre_cifra(regla)} de "
                    f"{formatear_cifra(condicion['umbral_importancia'], formato_cifra(regla))} "
                    f"o más en {_VENTANA_INDEFINIDO[granularidad_a]})")
            return (f"Avísame si {sujeto}{importancia}{coletilla} deja de "
                    f"tener actividad {cuando}.")
        if columna in personales:
            # la frase dice «un cliente (dato
            # personal oculto)» tal cual, sin nombrar a nadie.
            return (
                f"Avísame si {_sustantivo_personal(columna)} "
                f"{VALOR_PERSONAL_OCULTO} cuenta como importante "
                f"({nombre_cifra(regla)} de "
                f"{formatear_cifra(condicion['umbral_importancia'], formato_cifra(regla))} "
                f"o más en {_VENTANA_INDEFINIDO[granularidad_a]})"
                f"{coletilla} y deja de tener actividad {cuando}.")
        return (
            f"Avísame si una entidad importante de "
            f"{_nombre_llano_columna(columna)} ({nombre_cifra(regla)} de "
            f"{formatear_cifra(condicion['umbral_importancia'], formato_cifra(regla))} "
            f"o más en {_VENTANA_INDEFINIDO[granularidad_a]}){coletilla} "
            f"deja de tener actividad {cuando}.")
    cifra = nombre_cifra(regla)
    recorte = texto_recorte(regla, personales)
    if recorte:
        cifra = f"{cifra}, {recorte},"
    granularidad = regla["ventana"]["granularidad"]
    persistencia = int(condicion.get("persistencia") or 1)
    if condicion["tipo"] == "umbral":
        umbral = formatear_cifra(condicion["umbral"], formato_cifra(regla))
        verbo = {
            "menor": f"baja de {umbral}",
            "menor_igual": f"llega a {umbral} o menos",
            "mayor": f"sube de {umbral}",
            "mayor_igual": f"llega a {umbral} o más",
        }[condicion["comparador"]]
        if persistencia > 1:
            cuando = (f"durante "
                      f"{_texto_ventanas_seguidas(persistencia, granularidad)}")
        else:
            cuando = _VENTANA_TEXTO[granularidad]
        return f"Avísame si {cifra} {verbo} {cuando}."
    # Variación frente al periodo anterior equivalente.
    if condicion["unidad"] == "porcentaje":
        magnitud = formatear_cifra(condicion["umbral"], "porcentaje")
        cantidad = f"un {magnitud}"
    else:
        cantidad = formatear_cifra(condicion["umbral"], formato_cifra(regla))
    direccion = "baja" if condicion["comparador"].startswith("menor") else "sube"
    if condicion["comparador"] in ("menor", "mayor"):
        verbo = f"{direccion} más de {cantidad}"
    else:
        verbo = f"{direccion} {cantidad} o más"
    frase = (
        f"Avísame si {cifra} {verbo} {_PERIODO_ANTERIOR[granularidad]}")
    if persistencia > 1:
        frase += (f", durante "
                  f"{_texto_ventanas_seguidas(persistencia, granularidad)}")
    return frase + "."
