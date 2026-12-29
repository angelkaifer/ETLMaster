"""Piezas nacidas de un resultado enviado al Dashboard.

Naturaleza del resultado enviado, vistas elegibles sobre él y la
definición de arranque que compone el panel solo con lo enviado.
"""

import copy
import re
import uuid
from typing import Any

from .paneles_definicion import (
    _NO_SUMABLE,
    COLUMNAS_REJILLA,
    MAX_BANDAS_FLUJO,
    MAX_NODOS_FLUJO,
    MAX_PIEZAS_PANEL,
    VERSION_PANEL,
    VISTAS_ENVIADO,
    _error,
    _solapan,
    validar_definicion,
)

# El Dashboard nace solo de lo enviado
# desde el nodo Salida, compuesto según la naturaleza de cada
# resultado enviado. Solo piezas de datos: ni frescura, ni calidad,
# ni procedencia, ni actualizar son piezas de esta pantalla (viven
# en el resumen de Proyectos y en la tarjeta). La receta viaja en
# Opciones.enviado (rol y columnas); la cifra la sigue calculando el
# resultado enviado, nunca se guarda pintada ni se recalcula aquí.
_DINERO_ENVIADO = (
    "importe", "precio", "coste", "costo", "gasto", "ingreso",
    "facturacion", "salario", "sueldo", "margen", "beneficio",
    "venta", "cobro", "pago", "eur", "euro",
)
_FECHA_ENVIADO = re.compile(
    r"^\d{4}-\d{2}(-\d{2})?([T ]\d{2}:\d{2})?$|^\d{2}/\d{2}/\d{4}$"
)


def _es_numero(valor: Any) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def naturaleza_enviado(detalle: dict[str, Any]) -> dict[str, Any]:
    """Naturaleza de un resultado enviado para el arranque.

    Returns:
        Dict {naturaleza, columna_etiqueta, columna_valor, formato,
        forma, columna_corte} con naturaleza reparto, serie,
        cifra_unica, texto o tabla. La forma guarda la tarta o la
        rosquilla pedidas en el banco y la columna de corte es la
        segunda dimensión ya calculada (región en «región, mes,
        importe») que el filtro de la tarjeta puede enseñar.
        Sin medida presentable no se inventa cifra: tabla o texto
        tal cual salió.
    """
    tabla = detalle.get("tabla") or {}
    columnas = [c for c in (tabla.get("columnas") or []) if isinstance(c, dict)]
    filas = [f for f in (tabla.get("filas") or []) if isinstance(f, dict)]
    nombres = [str(c.get("nombre") or "") for c in columnas]
    if detalle.get("clase_dashboard") == "texto" or (
        detalle.get("texto") and not filas
    ):
        return {"naturaleza": "texto", "columna_etiqueta": None,
                "columna_valor": None, "formato": "numero",
                "forma": None, "columna_corte": None}
    if not columnas or not filas:
        return {"naturaleza": "tabla", "columna_etiqueta": None,
                "columna_valor": None, "formato": "numero",
                "forma": None, "columna_corte": None}
    grafico = detalle.get("grafico_banco") or detalle.get("grafico") or {}
    col_x = grafico.get("columna_x") or grafico.get("columna")
    col_y = grafico.get("columna_y")
    if col_x in nombres and col_y in nombres and len(filas) >= 1:
        tipo_grafico = str(grafico.get("tipo") or "")
        naturaleza = (
            "serie" if tipo_grafico in ("linea", "area")
            else "reparto" if tipo_grafico.startswith("barras")
            or tipo_grafico in ("tarta", "rosquilla")
            else None
        )
        if naturaleza and (len(filas) >= 2
                           or tipo_grafico in ("tarta", "rosquilla")):
            # La tarta pedida en el banco se enseña como tarta
            # completa con etiquetas, no como barras ni anillo;
            # la rosquilla conserva su centro tapado.
            forma = (tipo_grafico
                     if tipo_grafico in ("tarta", "rosquilla") else None)
            corte = grafico.get("columna_grupo")
            if corte not in nombres or corte in (col_x, col_y):
                # Barras simples sobre región×mes: la región que
                # trae la tabla es el corte ya calculado de la
                # tarjeta, no desaparece en silencio.
                corte = next(
                    (str(c.get("nombre")) for c in columnas
                     if str(c.get("nombre")) not in (col_x, col_y)
                     and c.get("tipo") not in (
                         "entero", "numero", "porcentaje")
                     and len({str(f.get(str(c.get("nombre"))))
                              for f in filas
                              if f.get(str(c.get("nombre")))
                              is not None}) >= 2),
                    None)
            return {"naturaleza": naturaleza, "columna_etiqueta": col_x,
                    "columna_valor": col_y,
                    "formato": _formato_enviado(col_y, columnas),
                    "forma": forma,
                    "columna_corte": corte}
    numericas = [
        c for c in columnas
        if c.get("tipo") in ("entero", "numero", "porcentaje")
        or all(_es_numero(f.get(c["nombre"]))
               for f in filas if f.get(c["nombre"]) is not None)
        and any(_es_numero(f.get(c["nombre"])) for f in filas)
    ]
    no_numericas = [c for c in columnas if c not in numericas]
    if len(columnas) == 1 and numericas and len(filas) == 1:
        valor = columnas[0]["nombre"]
        return {"naturaleza": "cifra_unica", "columna_etiqueta": None,
                "columna_valor": valor,
                "formato": _formato_enviado(valor, columnas),
                "forma": None, "columna_corte": None}
    if len(numericas) == 1 and len(no_numericas) == 2 and len(filas) >= 2:
        # Dos dimensiones y una cifra ya calculada por corte
        # (región, mes, importe): la primera dimensión es el corte
        # del filtro de la tarjeta y la segunda, la etiqueta. No
        # se suma nada en el Dashboard: cada corte trae sus filas.
        corte = no_numericas[0]["nombre"]
        etiqueta_corte = no_numericas[1]["nombre"]
        valor_corte = numericas[0]["nombre"]
        valores_etiqueta = [str(f.get(etiqueta_corte) or "")
                            for f in filas]
        temporal_corte = (
            no_numericas[1].get("tipo") in ("fecha", "fecha_hora")
            or (valores_etiqueta and all(
                _FECHA_ENVIADO.match(v.strip())
                for v in valores_etiqueta if v.strip())
                and any(v.strip() for v in valores_etiqueta)))
        return {
            "naturaleza": "serie" if temporal_corte else "reparto",
            "columna_etiqueta": etiqueta_corte,
            "columna_valor": valor_corte,
            "formato": _formato_enviado(valor_corte, columnas),
            "forma": None, "columna_corte": corte,
        }
    if len(columnas) != 2 or len(numericas) != 1 or len(no_numericas) != 1:
        return {"naturaleza": "tabla", "columna_etiqueta": None,
                "columna_valor": None, "formato": "numero",
                "forma": None, "columna_corte": None}
    etiqueta = no_numericas[0]["nombre"]
    valor = numericas[0]["nombre"]
    formato = _formato_enviado(valor, columnas)
    if len(filas) == 1:
        return {"naturaleza": "cifra_unica", "columna_etiqueta": etiqueta,
                "columna_valor": valor, "formato": formato,
                "forma": None, "columna_corte": None}
    valores_etiqueta = [str(f.get(etiqueta) or "") for f in filas]
    temporal = no_numericas[0].get("tipo") in ("fecha", "fecha_hora") or (
        valores_etiqueta
        and all(_FECHA_ENVIADO.match(v.strip()) for v in valores_etiqueta if v.strip())
        and any(v.strip() for v in valores_etiqueta)
    )
    return {
        "naturaleza": "serie" if temporal else "reparto",
        "columna_etiqueta": etiqueta,
        "columna_valor": valor,
        "formato": formato,
        "forma": None, "columna_corte": None,
    }


def _formato_enviado(nombre: str, columnas: list[dict[str, Any]]) -> str:
    columna = next((c for c in columnas if c.get("nombre") == nombre), {})
    if columna.get("tipo") == "porcentaje":
        return "porcentaje"
    limpio = re.sub(r"[^a-z ]", " ", str(nombre).lower())
    if any(palabra in limpio for palabra in _DINERO_ENVIADO):
        return "moneda"
    return "numero"


def _columnas_enviado(detalle: dict[str, Any]):
    tabla = detalle.get("tabla") or {}
    columnas = [c for c in (tabla.get("columnas") or []) if isinstance(c, dict)]
    filas = [f for f in (tabla.get("filas") or []) if isinstance(f, dict)]
    numericas, dimensiones = [], []
    for columna in columnas:
        nombre = str(columna.get("nombre") or "")
        valores = [f.get(nombre) for f in filas if f.get(nombre) is not None]
        es_numerica = columna.get("tipo") in ("entero", "numero", "porcentaje") or (
            bool(valores) and all(_es_numero(v) for v in valores))
        (numericas if es_numerica else dimensiones).append(columna)
    return columnas, filas, numericas, dimensiones


def _medida_vista(numericas: list[dict[str, Any]]) -> dict[str, Any] | None:
    return numericas[0] if numericas else None


def _motivo_no_sumable(columna: dict[str, Any], formato: str) -> str | None:
    nombre = str(columna.get("nombre") or "")
    limpio = re.sub(r"[^a-z ]", " ", nombre.lower())
    if formato == "porcentaje" or columna.get("tipo") == "porcentaje":
        return (f"«{nombre}» es un porcentaje: no se suma entre grupos; "
                "míralo en tabla o en gráfico.")
    if any(palabra in limpio for palabra in _NO_SUMABLE):
        return (f"«{nombre}» es una media o una tasa: sumarla entre "
                "grupos diría una cifra falsa; míralo en tabla o en gráfico.")
    return None


def compatibilidad_vista(detalle: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Qué tipos encajan con un resultado enviado, y por qué no.

    Returns:
        Dict vista -> {compatible, motivo, receta}: la receta
        propuesta (columnas y formato) si encaja; si no, el motivo
        en llano para decirlo en la propia ventana de añadir, sin
        añadir pieza rota ni convertir en silencio a otro tipo.
    """
    columnas, filas, numericas, dimensiones = _columnas_enviado(detalle)
    es_texto = detalle.get("clase_dashboard") == "texto" or (
        detalle.get("texto") and not filas)
    medida = _medida_vista(numericas)
    formato = (
        _formato_enviado(str(medida.get("nombre") or ""), columnas)
        if medida else "numero")
    if medida and medida.get("tipo") == "porcentaje":
        formato = "porcentaje"
    receta_base = {
        "columna_etiqueta": (
            str(dimensiones[0].get("nombre")) if dimensiones else None),
        "columna_destino": (
            str(dimensiones[1].get("nombre")) if len(dimensiones) > 1 else None),
        "columna_valor": (
            str(medida.get("nombre")) if medida else None),
        "formato": formato,
        "corte_elegido": None,
    }

    def vista(nombre: str, motivo: str | None, grande: bool = False):
        if motivo:
            return {"compatible": False, "motivo": motivo, "receta": None}
        return {"compatible": True, "motivo": None,
                "receta": {**receta_base, "vista": nombre, "grande": grande}}

    if es_texto or not columnas or not filas:
        motivo = (
            "Este resultado es un texto: no trae tabla que ver en "
            "otro tipo." if es_texto else
            "Este resultado enviado no trae filas todavía.")
        return {nombre: vista(nombre, motivo) for nombre in VISTAS_ENVIADO}
    salida: dict[str, dict[str, Any]] = {}
    salida["tabla"] = vista("tabla", None, grande=len(columnas) > 2)
    if not dimensiones:
        salida["grafico"] = vista(
            "grafico",
            "El gráfico necesita una columna de grupos (canal, "
            "provincia, mes…) y este resultado no la trae.")
    elif not medida:
        salida["grafico"] = vista(
            "grafico",
            "El gráfico necesita una cifra que repartir y este "
            "resultado no trae ninguna columna de cifra.")
    else:
        salida["grafico"] = vista("grafico", None)
    # Banda de cifras por grupo: nace del catálogo sobre un
    # resultado ya enviado (ventas por región), con su filtro
    # de grupo. Una media o tasa no se suma entre filas del
    # mismo grupo: se dice y no se inventa la cifra.
    if not dimensiones:
        salida["banda"] = vista(
            "banda",
            "Las cifras por grupo necesitan una columna de grupos "
            "(región, canal, mes…) y este resultado no la trae.")
    elif not medida:
        salida["banda"] = vista(
            "banda",
            "Las cifras por grupo necesitan una cifra que enseñar "
            "y este resultado no trae ninguna columna de cifra.")
    else:
        salida["banda"] = vista(
            "banda", _motivo_no_sumable(medida, formato),
            grande=True)
    # Flujo: dos dimensiones y medida sumable, sin negativos y con
    # nodos que se pueden leer.
    if len(dimensiones) < 2:
        salida["flujo"] = vista(
            "flujo",
            "El mapa de flujo necesita dos columnas de grupos (de "
            "dónde sale y a dónde llega, como canal y estado de "
            "cobro) y este resultado solo trae "
            + ("una." if dimensiones else "ninguna."))
    elif not medida:
        salida["flujo"] = vista(
            "flujo",
            "El mapa de flujo necesita una cifra sumable que lleven "
            "las bandas y este resultado no trae ninguna.")
    else:
        motivo = _motivo_no_sumable(medida, formato)
        nombre_medida = str(medida.get("nombre"))
        if not motivo and any(
                _es_numero(f.get(nombre_medida))
                and float(f[nombre_medida]) < 0 for f in filas):
            motivo = (
                f"«{nombre_medida}» trae valores negativos: una banda "
                "no puede llevar menos que nada; míralo en tabla o "
                "en gráfico.")
        if not motivo:
            origen = str(dimensiones[0].get("nombre"))
            destino = str(dimensiones[1].get("nombre"))
            nodos = {str(f.get(origen)) for f in filas} | {
                str(f.get(destino)) for f in filas}
            bandas = {(str(f.get(origen)), str(f.get(destino))) for f in filas}
            if len(nodos) > MAX_NODOS_FLUJO or len(bandas) > MAX_BANDAS_FLUJO:
                motivo = (
                    f"Serían {len(nodos)} nodos y {len(bandas)} bandas: "
                    "demasiados para leer el flujo de un vistazo; "
                    "agrupa el resultado en Salida o míralo en tabla.")
        salida["flujo"] = vista("flujo", motivo, grande=True)
    if not medida:
        salida["indicador"] = vista(
            "indicador",
            "El indicador en caliente necesita una cifra que sumar "
            "y este resultado no trae ninguna columna de cifra.")
    else:
        salida["indicador"] = vista(
            "indicador", _motivo_no_sumable(medida, formato))
    return salida


def _etiqueta_vista(valor: Any) -> str:
    if valor is None or valor == "":
        return "Sin valor"
    return str(valor)


def _decimales_vista(valor: float, formato: str) -> int:
    if formato == "moneda":
        return 2
    if float(valor).is_integer():
        return 0
    texto = f"{abs(float(valor)):.4f}".rstrip("0")
    return min(4, len(texto.split(".")[1]) if "." in texto else 0)


def vista_elegida(detalle: dict[str, Any], receta: dict[str, Any],
                  filtros: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Datos de una vista desde el resultado vigente.

    La misma cuenta que pinta el lienzo: tabla tal cual salió (sin
    fila añadida ni total automático), gráfico por grupos ordenado
    por cifra de mayor a menor (orden declarado), flujo con nodos
    y bandas que cuadran e indicador con la suma de la medida.

    Raises:
        ValueError: en llano si la vista no encaja con el resultado
            vigente (la pieza sale como aviso en su hueco).
    """
    from .contrato import formatear_valor_indicador, producir_flujo

    compat = compatibilidad_vista(detalle)
    vista = str(receta.get("vista") or "")
    if vista not in compat or not compat[vista]["compatible"]:
        motivo = (compat.get(vista) or {}).get("motivo") or (
            "Este tipo no encaja con el resultado enviado.")
        raise ValueError(motivo)
    columnas, filas, _numericas, _dimensiones = _columnas_enviado(detalle)
    filas = filas_filtro_arriba(filas, columnas, filtros)
    formato = str(receta.get("formato") or "numero")
    col_valor = receta.get("columna_valor")
    col_etiqueta = receta.get("columna_etiqueta")
    col_destino = receta.get("columna_destino")
    if vista == "tabla":
        return {"columnas": columnas, "filas": filas,
                "formato": formato, "columna_valor": col_valor}
    if vista == "grafico":
        grupos: dict[str, float] = {}
        for fila in filas:
            valor = fila.get(col_valor)
            if not _es_numero(valor):
                continue
            etiqueta = _etiqueta_vista(fila.get(col_etiqueta))
            grupos[etiqueta] = grupos.get(etiqueta, 0.0) + float(valor)
        pares = [{"etiqueta": etiqueta, "valor": valor}
                 for etiqueta, valor in sorted(
                     grupos.items(), key=lambda par: -par[1])]
        if receta.get("forma") in ("reparto", "tarta", "rosquilla"):
            total = sum(par["valor"] for par in pares)
            if total > 0 and all(par["valor"] >= 0 for par in pares):
                for par in pares:
                    par["porcentaje"] = 100.0 * par["valor"] / total
        return {"pares": pares, "formato": formato,
                "columna_etiqueta": col_etiqueta,
                "columna_valor": col_valor,
                "orden": "por cifra, de mayor a menor"}
    if vista == "banda":
        # Cada grupo, su tarjeta de cifra en el orden del
        # resultado; filas repetidas del mismo grupo se suman
        # como en la vista gráfico. Con grupo elegido en el
        # filtro, su cifra grande sola con su etiqueta.
        grupos_banda: dict[str, float] = {}
        for fila in filas:
            valor = fila.get(col_valor)
            if not _es_numero(valor):
                continue
            etiqueta = _etiqueta_vista(fila.get(col_etiqueta))
            grupos_banda[etiqueta] = (
                grupos_banda.get(etiqueta, 0.0) + float(valor))
        pares_banda = [{"etiqueta": etiqueta, "valor": valor}
                       for etiqueta, valor in grupos_banda.items()]
        elegido = receta.get("corte_elegido")
        elegido = str(elegido) if elegido else None
        caducado = bool(elegido and elegido not in grupos_banda)
        if elegido and not caducado:
            valor_solo = grupos_banda[elegido]
            decimales_solo = _decimales_vista(valor_solo, formato)
            return {
                "valor": valor_solo,
                "valor_formateado": formatear_valor_indicador(
                    valor_solo, formato,
                    "EUR" if formato == "moneda" else None,
                    decimales_solo),
                "etiqueta": elegido,
                "formato": formato, "decimales": decimales_solo,
                "columna_etiqueta": col_etiqueta,
                "columna_valor": col_valor,
                "corte": {
                    "columna": col_etiqueta,
                    "valores": list(grupos_banda),
                    "elegido": elegido, "caducado": False,
                    "declaracion": (
                        f"Corte enseñado: "
                        f"{str(col_etiqueta or '').replace('_', ' ')}"
                        f" = {elegido}, de lo ya calculado en el "
                        "banco."),
                },
                "resumen": (
                    f"Corte enseñado: "
                    f"{str(col_etiqueta or '').replace('_', ' ')}"
                    f" = {elegido}, de lo ya calculado en el banco."),
            }
        salida_banda: dict[str, Any] = {
            "pares": pares_banda, "formato": formato,
            "columna_etiqueta": col_etiqueta,
            "columna_valor": col_valor,
            "orden": "el del resultado conectado",
            "corte": {
                "columna": col_etiqueta,
                "valores": list(grupos_banda),
                "elegido": None, "caducado": caducado,
                "declaracion": (
                    "Todo lo enviado, sin grupo elegido: cada "
                    "tarjeta es un grupo ya calculado en el banco."
                    + (" El grupo que tenías elegido ya no viene "
                       "en el resultado y se enseña todo lo "
                       "enviado." if caducado else "")),
            },
        }
        if caducado:
            salida_banda["resumen"] = salida_banda["corte"][
                "declaracion"]
        return salida_banda
    if vista == "flujo":
        bandas: dict[tuple[str, str], float] = {}
        for fila in filas:
            valor = fila.get(col_valor)
            if not _es_numero(valor):
                continue
            pareja = (_etiqueta_vista(fila.get(col_etiqueta)),
                      _etiqueta_vista(fila.get(col_destino)))
            bandas[pareja] = bandas.get(pareja, 0.0) + float(valor)
        pieza = producir_flujo(
            "vista-elegida", "Mapa de flujo", str(col_etiqueta),
            str(col_destino), str(col_valor),
            [{"origen": origen, "destino": destino, "valor": valor}
             for (origen, destino), valor in sorted(
                 bandas.items(), key=lambda par: -par[1])],
            formato=formato,
            decimales=2 if formato == "moneda" else None)
        return pieza["datos"]
    # Indicador en caliente: suma de la medida del resultado vigente.
    valor = sum(float(f[col_valor]) for f in filas
                if _es_numero(f.get(col_valor)))
    decimales = _decimales_vista(valor, formato)
    return {
        "valor": valor,
        "valor_formateado": formatear_valor_indicador(
            valor, formato, "EUR" if formato == "moneda" else None,
            decimales),
        "formato": formato, "decimales": decimales,
        "columna_valor": col_valor, "en_caliente": True,
    }


def _etiqueta_enviado(valor: Any) -> str:
    """Etiqueta de grupo como la pinta el lienzo."""
    if valor is None or valor == "":
        return "Sin valor"
    texto = str(valor)
    fecha = re.match(r"^(\d{4})-(\d{2})-(\d{2})", texto)
    if fecha:
        return f"{fecha[3]}/{fecha[2]}/{fecha[1]}"
    mes = re.match(r"^(\d{4})-(\d{2})$", texto)
    if mes:
        return f"{mes[2]}/{mes[1]}"
    return texto


_ETIQUETAS_CIFRA_KPI = {
    "total_general": "Total general",
    "suma_resultados": "Suma de los resultados",
    "resultado": "Resultado",
    "diferencia": "Diferencia de medias",
    "media": "Media",
    "mediana": "Mediana",
}


def cifra_kpi_enviada(detalle: dict[str, Any]) -> dict[str, Any] | None:
    """Cifra que manda de un cable de cifra, sin elegir a ciegas.

    Orden fijo y declarado: total general, suma de los resultados,
    resultado, y si solo hay una cifra numérica, esa. Con varias y
    ninguna que mande devuelve ``None`` y la tarjeta lo dice en
    llano en vez de enseñar una cualquiera como si fuera el KPI.
    La etiqueta va en llano, sin la clave cruda ni código.
    """
    cifra = detalle.get("cifra")
    if not isinstance(cifra, dict) or not cifra:
        return None
    numericas = {
        clave: valor for clave, valor in cifra.items()
        if _es_numero(valor)
    }
    if not numericas:
        return None
    clave = next(
        (c for c in ("total_general", "suma_resultados", "resultado")
         if c in numericas),
        next(iter(numericas)) if len(numericas) == 1 else None,
    )
    if clave is None:
        return None
    tabla = detalle.get("tabla") or {}
    columnas = [c for c in (tabla.get("columnas") or [])
                if isinstance(c, dict)]
    numericas_tabla = [
        c for c in columnas
        if c.get("tipo") in ("entero", "numero", "porcentaje")]
    columna_valor = (
        str(numericas_tabla[-1].get("nombre") or "")
        if numericas_tabla else "")
    formato = (_formato_enviado(columna_valor, columnas)
               if columna_valor else "numero")
    # Un conteo no lleva euros aunque la columna se llame importe:
    # si la cifra que manda es entera y la medida es de conteo, el
    # formato de la columna ya lo dice; sin columna, número.
    etiqueta = _ETIQUETAS_CIFRA_KPI.get(
        clave, clave.replace("_", " ").strip().capitalize())
    if columna_valor and clave in ("total_general", "suma_resultados"):
        medida = columna_valor.replace("_", " ").strip()
        # «total de importe» ya dice total: no se repite.
        for prefijo in ("total de ", "suma de ", "media de "):
            if medida.lower().startswith(prefijo):
                medida = medida[len(prefijo):]
                break
        etiqueta = f"{etiqueta} de {medida}"
    return {
        "valor": float(numericas[clave]),
        "etiqueta": etiqueta,
        "formato": formato,
        "columna_valor": columna_valor or None,
        "clave": clave,
    }


def vista_enviado(detalle: dict[str, Any],
              receta: dict[str, Any],
              filtros: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Datos de una pieza enviada desde el resultado vigente.

    Espejo de ``contenidoEnviado`` en el lienzo: la cifra es la
    del resultado enviado, en su orden y con su formato, sin
    recalcular ni añadir fila ni total. La foto de exportación
    (Compartir · Exportar por resultado y panel entero) congela
    esto mismo; antes solo resolvía las piezas y las
    —las que nacen al enviar desde Salida— salían vacías con
    0 filas pese a verse en pantalla.
    """
    from .contrato import formatear_valor_indicador

    rol = str(receta.get("rol") or "")
    formato = str(receta.get("formato") or "numero")
    col_etiqueta = receta.get("columna_etiqueta")
    col_valor = receta.get("columna_valor")
    tabla = detalle.get("tabla") or {}
    columnas = [c for c in (tabla.get("columnas") or [])
                if isinstance(c, dict)]
    filas = [f for f in (tabla.get("filas") or [])
             if isinstance(f, dict)]
    # Corte ya calculado: la receta lo trae o se reconoce de la
    # naturaleza (paneles guardados antes). Elegir un corte
    # solo enseña sus filas; nunca se suma un total en la foto.
    col_corte = receta.get("columna_corte")
    if not col_corte and rol in ("reparto", "serie", "tabla"):
        natura = naturaleza_enviado(detalle)
        if natura.get("columna_corte") and (
                rol == "tabla"
                or natura.get("columna_etiqueta") == col_etiqueta):
            col_corte = natura["columna_corte"]
            if rol == "tabla" and not col_etiqueta:
                col_etiqueta = natura.get("columna_etiqueta")
                col_valor = col_valor or natura.get("columna_valor")
                formato = str(natura.get("formato") or formato)
    corte = None
    if col_corte and any(c.get("nombre") == col_corte
                         for c in columnas):
        valores_corte: list[str] = []
        for fila in filas:
            valor_corte = _etiqueta_enviado(fila.get(col_corte))
            if valor_corte not in valores_corte:
                valores_corte.append(valor_corte)
        if len(valores_corte) >= 2:
            elegido = receta.get("corte_elegido")
            elegido = str(elegido) if elegido else None
            caducado = bool(elegido and elegido not in valores_corte)
            if caducado:
                elegido = None
            corte = {
                "columna": col_corte,
                "valores": valores_corte,
                "elegido": elegido,
                "caducado": caducado,
                "declaracion": (
                    f"Corte enseñado: {str(col_corte).replace('_', ' ')}"
                    f" = {elegido}, de lo ya calculado en el banco; "
                    "el resto de cortes no entra en esta foto."
                    if elegido else
                    "Todo lo enviado, sin corte puesto: cada fila "
                    "es un corte ya calculado en el banco, sin "
                    "total sumado en el Dashboard."
                    + (" El corte que tenías puesto ya no viene en "
                       "el resultado y se enseña todo lo enviado."
                       if caducado else "")),
            }
    # Mismo orden que pantalla: primero el filtro de arriba y
    # después el corte de la tarjeta. Al revés, una intersección
    # vacía se leía como valor caducado y la foto enseñaba filas
    # que la pantalla no enseñaba.
    filas = filas_filtro_arriba(filas, columnas, filtros)
    if corte and corte["elegido"] and rol != "cifra":
        filas = [f for f in filas
                 if _etiqueta_enviado(f.get(corte["columna"]))
                 == corte["elegido"]]
    if rol == "texto":
        texto = detalle.get("texto")
        if not texto:
            return {"aviso": True,
                    "texto": "Este resultado no trae texto que "
                             "enseñar."}
        return {"texto": texto}
    if not filas and not (rol == "cifra" and (
            receta.get("naturaleza") == "cifra_kpi"
            or detalle.get("clase_dashboard") == "cifra")):
        return {"aviso": True,
                "texto": "Sin filas con el filtro de arriba."
                         if filtros else
                         "Este resultado enviado no trae filas "
                         "que enseñar todavía."}
    if rol == "tabla":
        salida_tabla: dict[str, Any] = {
            "columnas": columnas, "filas": filas,
            "formato": formato, "columna_valor": col_valor}
        if corte:
            salida_tabla["corte"] = corte
            salida_tabla["resumen"] = corte["declaracion"]
        return salida_tabla
    if rol == "cifra" and (
            receta.get("naturaleza") == "cifra_kpi"
            or detalle.get("clase_dashboard") == "cifra"):
        kpi = cifra_kpi_enviada(detalle)
        if kpi is None:
            return {"aviso": True,
                    "texto": "Este resultado trae varias cifras y "
                             "ninguna manda como total: no se elige "
                             "una a ciegas. Conecta su tabla o su "
                             "gráfico, o deja una sola cifra en la "
                             "pieza del banco."}
        decimales_kpi = _decimales_vista(kpi["valor"], kpi["formato"])
        return {
            "valor": kpi["valor"],
            "valor_formateado": formatear_valor_indicador(
                kpi["valor"], kpi["formato"],
                "EUR" if kpi["formato"] == "moneda" else None,
                decimales_kpi),
            "etiqueta": kpi["etiqueta"],
            "formato": kpi["formato"], "decimales": decimales_kpi,
            "columna_valor": kpi["columna_valor"],
        }
    pares = [{
        "etiqueta": (_etiqueta_enviado(fila.get(col_etiqueta))
                     if col_etiqueta else str(
                         detalle.get("nombre") or "")),
        "valor": fila.get(col_valor) if col_valor else None,
    } for fila in filas]
    if rol == "cifra" and receta.get("naturaleza") == "cifra_unica":
        par = pares[0]
        valor = par["valor"]
        if not _es_numero(valor):
            return {"aviso": True,
                    "texto": "Este resultado no trae una cifra "
                             "que congelar."}
        decimales = _decimales_vista(float(valor), formato)
        return {
            "valor": float(valor),
            "valor_formateado": formatear_valor_indicador(
                float(valor), formato,
                "EUR" if formato == "moneda" else None, decimales),
            "etiqueta": par["etiqueta"],
            "formato": formato, "decimales": decimales,
            "columna_valor": col_valor,
        }
    if rol == "cifra" and receta.get("corte_elegido"):
        # Filtro de la banda: el grupo elegido se enseña como
        # cifra grande sola, con su etiqueta; sin grupo, la banda.
        elegido_grupo = str(receta["corte_elegido"])
        par_grupo = next(
            (par for par in pares
             if par["etiqueta"] == elegido_grupo), None)
        if par_grupo is not None and _es_numero(par_grupo["valor"]):
            decimales_grupo = _decimales_vista(
                float(par_grupo["valor"]), formato)
            return {
                "valor": float(par_grupo["valor"]),
                "valor_formateado": formatear_valor_indicador(
                    float(par_grupo["valor"]), formato,
                    "EUR" if formato == "moneda" else None,
                    decimales_grupo),
                "etiqueta": par_grupo["etiqueta"],
                "formato": formato, "decimales": decimales_grupo,
                "columna_valor": col_valor,
                "corte": {
                    "columna": col_etiqueta,
                    "elegido": elegido_grupo,
                    "declaracion": (
                        f"Corte enseñado: "
                        f"{str(col_etiqueta or '').replace('_', ' ')}"
                        f" = {elegido_grupo}, de lo ya calculado "
                        "en el banco."),
                },
                "resumen": (
                    f"Corte enseñado: "
                    f"{str(col_etiqueta or '').replace('_', ' ')}"
                    f" = {elegido_grupo}, de lo ya calculado en "
                    "el banco."),
            }
    forma = str(receta.get("forma") or
                ("linea" if rol == "serie" else "barras"))
    # La tarta se congela como tarta con sus porciones y
    # porcentajes; «reparto» de Editar pieza es la misma tarta.
    tipo_grafico = {"barras": "barras", "columnas": "barras",
                    "linea": "linea", "reparto": "tarta",
                    "tarta": "tarta",
                    "rosquilla": "rosquilla"}.get(forma, "barras")
    total_pares = sum(float(par["valor"]) for par in pares
                      if _es_numero(par["valor"]))
    tarta_posible = tipo_grafico in ("tarta", "rosquilla") \
        and total_pares > 0 and all(
            not _es_numero(par["valor"]) or float(par["valor"]) >= 0
            for par in pares)
    pares_foto = []
    for par in pares:
        par_foto = dict(par)
        if tarta_posible and _es_numero(par["valor"]):
            par_foto["porcentaje"] = (
                100.0 * float(par["valor"]) / total_pares)
        pares_foto.append(par_foto)
    salida: dict[str, Any] = {
        "pares": pares_foto,
        "formato": formato,
        "columna_etiqueta": col_etiqueta,
        "columna_valor": col_valor,
        "orden": "el del resultado enviado",
        "tipo_grafico": tipo_grafico,
        "puntos": [{"x": par["etiqueta"], "y": par["valor"],
                    "serie": None,
                    "extras": ({"porcentaje": par["porcentaje"]}
                               if "porcentaje" in par else {})}
                   for par in pares_foto
                   if _es_numero(par["valor"])],
        "extras": {"formato_y": formato, "forma": forma},
    }
    if corte:
        salida["corte"] = corte
        salida["resumen"] = corte["declaracion"]
    if tipo_grafico in ("tarta", "rosquilla") and not tarta_posible:
        # Sin tarta falsa: la foto lleva la lista con sus cifras
        # y el porqué en llano, como la tarjeta.
        salida["resumen"] = (
            "Esto no se puede pintar como tarta: hay cifras "
            "negativas o el total suma cero. Se enseña la lista "
            "con sus cifras exactas; para comparar con signo, "
            "usa barras.")
    return salida


def hueco_rejilla_vista(
        piezas: list[dict[str, Any]], grande: bool = False) -> dict[str, int]:
    """Primer hueco libre de la rejilla ordenada.

    Tarjeta uniforme de 6x4 (dos por fila); una pieza grande ocupa
    dos huecos (12x4) y se declara así. Lo ya colocado no se mueve:
    se busca hueco alineado libre y, si no hay, debajo de todo.
    """
    ancho, alto = (12, 4) if grande else (6, 4)
    ocupadas = [p["posicion"] for p in piezas if isinstance(p, dict)
                and isinstance(p.get("posicion"), dict)]
    fondo = max((o["y"] + o["alto"] for o in ocupadas), default=0)
    y = 0
    while y <= fondo + alto:
        for x in ((0,) if grande else (0, 6)):
            candidata = {"x": x, "y": y, "ancho": ancho, "alto": alto}
            if not any(_solapan(candidata, otra) for otra in ocupadas):
                return candidata
        y += alto
    return {"x": 0, "y": fondo, "ancho": ancho, "alto": alto}


def rol_propio_pieza_enviada(
    informe: dict[str, Any],
) -> str | None:
    """Rol de la única pieza que manda una pieza conectada a Salida.

    Salida manda solo la pieza conectada, no sus pasos previos:
    un gráfico conectado llega solo como gráfico, sin las cifras
    ni la tabla del paso que lo alimenta; un texto, solo como
    texto; el resto, solo como su tabla. Sin pieza conectada
    (informe clásico enviado) devuelve ``None`` y manda la
    composición de siempre.
    """
    if not informe.get("pieza_id"):
        return None
    clase = str(informe.get("clase_dashboard") or "tabla")
    if clase == "cifra":
        # Solo el cable de cifra: tarjeta KPI, no la tabla de la
        # pieza que la calculó.
        return "cifra"
    if clase == "texto":
        return "texto"
    if clase == "grafico":
        grafico = informe.get("grafico_banco") or {}
        if not grafico.get("tipo"):
            # Sin gráfico que enseñar (la pieza falló), su tarjeta
            # lo dice en su tabla vacía, sin inventar un gráfico.
            return "tabla"
        return (
            "serie" if str(grafico.get("tipo")) in ("linea", "area")
            else "reparto"
        )
    return "tabla"


def _columnas_filtro_arriba(
    informe: dict[str, Any],
) -> list[str]:
    """Dimensiones ya calculadas que el filtro de arriba puede mirar.

    La etiqueta y el corte de la naturaleza, y en una tabla sin
    naturaleza clara sus columnas de dimensión. Nunca una medida:
    filtrar por la cifra sería recalcular, y aquí solo se enseña
    lo ya calculado.
    """
    natura = naturaleza_enviado(informe)
    candidatas = [natura.get("columna_corte"),
                  natura.get("columna_etiqueta")]
    if natura["naturaleza"] == "tabla":
        _columnas, _filas, _numericas, dimensiones = \
            _columnas_enviado(informe)
        candidatas.extend(
            str(c.get("nombre") or "") for c in dimensiones)
    resultado: list[str] = []
    for candidata in candidatas:
        if candidata and candidata not in resultado:
            resultado.append(str(candidata))
    return resultado


def filtros_arriba_enviados(
    informes: list[dict[str, Any]],
    piezas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Filtros de arriba nacidos de lo enviado, uno por columna.

    Cada dimensión ya calculada con 2 a 20 valores entra en la
    barra de arriba con los valores unidos de los resultados que
    la traen. Sin dimensión filtrable no nace filtro inventado.
    La receta no lleva salida: no recalcula en servidor, solo
    filtra la visualización de cada pieza que trae la columna;
    la que no la trae se queda igual.
    """
    valores_por_columna: dict[str, list[str]] = {}
    columnas_por_informe: dict[str, set[str]] = {}
    for informe in informes:
        tabla = informe.get("tabla") or {}
        filas = [f for f in (tabla.get("filas") or [])
                 if isinstance(f, dict)]
        nombres = {
            str(c.get("nombre") or "")
            for c in (tabla.get("columnas") or [])
            if isinstance(c, dict)}
        columnas_por_informe[str(informe.get("id"))] = nombres
        for columna in _columnas_filtro_arriba(informe):
            if columna not in nombres:
                continue
            valores = valores_por_columna.setdefault(columna, [])
            for fila in filas:
                valor = fila.get(columna)
                if valor is None or valor == "":
                    continue
                texto = str(valor)
                if texto not in valores:
                    valores.append(texto)
    filtros: list[dict[str, Any]] = []
    for columna, valores in valores_por_columna.items():
        if not 2 <= len(valores) <= 20 or len(filtros) >= 6:
            continue
        afectadas = [
            str(pieza["id"]) for pieza in piezas
            if columna in columnas_por_informe.get(
                str(pieza.get("informe_id")), set())]
        if not afectadas:
            continue
        titulo = columna.replace("_", " ").strip()
        titulo = titulo[:1].upper() + titulo[1:]
        filtros.append({
            "id": "filtro-enviado-" + re.sub(
                r"[^A-Za-z0-9_-]", "-", columna)[:56],
            "tipo": "filtro",
            "titulo": titulo[:200],
            "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
            "bloqueada": False,
            "informe_id": None,
            "datos": {
                "avisos": [],
                "tipo_filtro": "categoria",
                "seleccion": None,
                "limites": None,
                "opciones": [
                    {"valor": valor,
                     "etiqueta": _etiqueta_enviado(valor)}
                    for valor in valores],
                "afectadas": afectadas,
            },
            "opciones": {
                "arranque": {
                    "rol": "filtro_categoria",
                    "columna": columna,
                }
            },
        })
    return filtros


def filas_filtro_arriba(
    filas: list[dict[str, Any]],
    columnas: list[dict[str, Any]],
    filtros: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Filas que pasan el filtro de arriba, sin recalcular nada.

    Solo filtra la pieza cuya tabla trae la columna; la que no
    la trae se queda igual. Si ningún valor elegido viene ya en
    este resultado, se enseña todo lo suyo: la selección caducó
    para esta pieza y no se la deja vacía en silencio.
    """
    nombres = {str(c.get("nombre") or "") for c in columnas
               if isinstance(c, dict)}
    resultado = filas
    for filtro in filtros or []:
        if not isinstance(filtro, dict):
            continue
        receta = (filtro.get("opciones") or {}).get("arranque") or {}
        if receta.get("rol") != "filtro_categoria" \
                or receta.get("salida_id"):
            continue
        columna = receta.get("columna")
        seleccion = (filtro.get("datos") or {}).get("seleccion")
        if not columna or columna not in nombres \
                or not isinstance(seleccion, list) \
                or not seleccion:
            continue
        elegidos = {str(valor) for valor in seleccion}
        presentes = {
            str(fila.get(columna)) for fila in resultado
            if fila.get(columna) is not None
            and fila.get(columna) != ""}
        if not elegidos & presentes:
            continue
        resultado = [
            fila for fila in resultado
            if str(fila.get(columna)) in elegidos]
    return resultado


def definicion_arranque_enviados(
    informes: list[dict[str, Any]],
) -> dict[str, Any]:
    """Arranque dinámico solo desde resultados enviados.

    Una pieza conectada a la Salida manda solo ella: su gráfico,
    su texto o su tabla, sin cifras ni tabla de sus pasos previos.
    Un informe clásico enviado se compone según su naturaleza:
    reparto por grupos con banda de cifras, gráfico entero y tabla
    exacta; serie con línea y tabla; cifra única con tarjeta
    grande y tabla; texto o sin medida presentable, su texto o su
    tabla tal cual. Con varios enviados, el primero manda en la
    primera vista y el resto entra debajo en orden de envío, sin
    taparlo. Sin enviados, definición vacía: el vacío dice qué
    falta, sin piezas de salidas no enviadas.

    Args:
        informes: detalles de resultados enviados (id, nombre,
            tabla, clase y gráfico si lo hay), en orden de envío.

    Returns:
        Definición validada, todavía sin persistir.
    """
    piezas: list[dict[str, Any]] = []
    ids_usados: set[str] = set()
    y = 0

    def id_unico(informe_id: str, rol: str) -> str:
        base = "enviado-" + re.sub(
            r"[^A-Za-z0-9_-]", "-", str(informe_id)
        )[:56] + "-" + rol
        candidato = base
        sufijo = 2
        while candidato in ids_usados:
            candidato = f"{base[:72]}-{sufijo}"
            sufijo += 1
        ids_usados.add(candidato)
        return candidato

    for informe in informes:
        if len(piezas) >= MAX_PIEZAS_PANEL:
            break
        nombre = str(informe.get("nombre") or "Resultado enviado")[:200]
        informe_id = str(informe["id"])
        natura = naturaleza_enviado(informe)
        receta = {"enviado": {
            "rol": None,
            "naturaleza": natura["naturaleza"],
            "columna_etiqueta": natura["columna_etiqueta"],
            "columna_valor": natura["columna_valor"],
            "formato": natura["formato"],
        }}
        if natura.get("forma"):
            receta["enviado"]["forma"] = natura["forma"]
        if natura.get("columna_corte"):
            receta["enviado"]["columna_corte"] = \
                natura["columna_corte"]

        def pieza(rol: str, tipo: str, titulo: str,
                  posicion: dict[str, int],
                  informe_id: str = informe_id,
                  receta: dict[str, Any] = receta) -> dict[str, Any]:
            opciones = copy.deepcopy(receta)
            opciones["enviado"]["rol"] = rol
            return {
                "id": id_unico(informe_id, rol),
                "tipo": tipo,
                "titulo": titulo[:200],
                "posicion": posicion,
                "informe_id": informe_id,
                "opciones": opciones,
            }

        naturaleza = natura["naturaleza"]
        etiqueta = natura["columna_etiqueta"] or "grupo"
        # El gráfico nace entero: su alto crece con los grupos o
        # puntos que trae, para que ningún grupo quede cortado
        # por abajo ni tras scroll dentro de la pieza.
        filas = (informe.get("tabla") or {}).get("filas") or []
        grupos = len(filas) if isinstance(filas, list) else 0
        # De una pasada: el alto nace para enseñar todos los
        # grupos sin scroll dentro de la pieza, también 50.
        if natura.get("forma") in ("tarta", "rosquilla"):
            alto_grafico = 7 if grupos <= 4 else 8 if grupos <= 8 \
                else 10
        else:
            # Celda de lectura de 64 px: cabecera, filtro y
            # cuenta, y unos 54 px por grupo visible (con corte,
            # los grupos de un corte, no todas las filas). El
            # alto guardado tiene tope; en lectura la vista
            # crece según los grupos visibles del corte puesto.
            # Sin hueco de más: 3 grupos no nacen en una tarjeta
            # medio vacía.
            visibles = grupos
            if natura.get("columna_etiqueta") and isinstance(
                    filas, list):
                visibles = len({
                    str(f.get(natura["columna_etiqueta"]))
                    for f in filas if isinstance(f, dict)}) or grupos
            alto_grafico = max(
                5, min(24, -(-(190 + 54 * visibles) // 64)))
        alto_tabla = 4 if grupos <= 5 else 5 if grupos <= 8 else \
            6 if grupos <= 12 else 8
        rol_propio = rol_propio_pieza_enviada(informe)
        if rol_propio is not None:
            # Solo la pieza conectada, con su nombre: nada de sus
            # pasos previos acompaña en el panel.
            if rol_propio == "cifra":
                alto = 3
                receta_cifra = copy.deepcopy(receta)
                receta_cifra["enviado"]["naturaleza"] = "cifra_kpi"
                pieza_cifra = pieza(
                    "cifra", "indicador", nombre,
                    {"x": 0, "y": y, "ancho": 12, "alto": alto},
                    receta=receta_cifra)
                nuevas = [pieza_cifra]
            elif rol_propio in ("reparto", "serie"):
                alto = alto_grafico if rol_propio == "reparto" else 5
                nuevas = [pieza(rol_propio, "grafico", nombre,
                                {"x": 0, "y": y, "ancho": 12,
                                 "alto": alto})]
            elif rol_propio == "texto":
                alto = 3
                nuevas = [pieza("texto", "texto", nombre,
                                {"x": 0, "y": y, "ancho": 12,
                                 "alto": alto})]
            else:
                alto = alto_tabla
                nuevas = [pieza("tabla", "tabla", nombre,
                                {"x": 0, "y": y, "ancho": 12,
                                 "alto": alto})]
        elif naturaleza == "reparto":
            nuevas = [
                pieza("cifra", "indicador", nombre,
                      {"x": 0, "y": y, "ancho": 12, "alto": 3}),
                pieza("reparto", "grafico", f"Reparto por {etiqueta}",
                      {"x": 0, "y": y + 3, "ancho": 12,
                       "alto": alto_grafico}),
                pieza("tabla", "tabla", "Tabla exacta",
                      {"x": 0, "y": y + 3 + alto_grafico, "ancho": 12,
                       "alto": alto_tabla}),
            ]
            alto = 3 + alto_grafico + alto_tabla
        elif naturaleza == "serie":
            nuevas = [
                pieza("serie", "grafico", nombre,
                      {"x": 0, "y": y, "ancho": 12, "alto": 5}),
                pieza("tabla", "tabla", "Tabla exacta",
                      {"x": 0, "y": y + 5, "ancho": 12,
                       "alto": alto_tabla}),
            ]
            alto = 5 + alto_tabla
        elif naturaleza == "cifra_unica":
            nuevas = [
                pieza("cifra", "indicador", nombre,
                      {"x": 0, "y": y, "ancho": 12, "alto": 3}),
                pieza("tabla", "tabla", "Tabla exacta",
                      {"x": 0, "y": y + 3, "ancho": 12,
                       "alto": alto_tabla}),
            ]
            alto = 3 + alto_tabla
        elif naturaleza == "texto":
            nuevas = [pieza("texto", "texto", nombre,
                            {"x": 0, "y": y, "ancho": 12, "alto": 3})]
            alto = 3
        else:
            nuevas = [pieza("tabla", "tabla", nombre,
                            {"x": 0, "y": y, "ancho": 12, "alto": 4})]
            alto = 4
        if len(piezas) + len(nuevas) > MAX_PIEZAS_PANEL:
            break
        piezas.extend(nuevas)
        y += alto
    return validar_definicion({
        "version": VERSION_PANEL,
        "modo_vista": "panel",
        "filtros": filtros_arriba_enviados(informes, piezas),
        "piezas": piezas,
        "arranque": {
            "salida_id": None,
            "primera_visita_hecha": True,
            "descartadas": [],
        },
    })


def es_pieza_salud_arranque(pieza: dict[str, Any]) -> bool:
    """Pieza de salud/frescura del arranque antiguo.

    Solo la de arranque (rol alertas de su receta); una alerta que
    la persona creó sobre sus cifras es suya y no se toca.
    """
    receta = ((pieza.get("opciones") or {}).get("arranque") or {})
    return receta.get("rol") == "alertas" or pieza.get("id") == "arranque-alertas"


def duplicar_pieza(definicion: dict[str, Any], pieza_id: str) -> dict[str, Any]:
    """Duplica una pieza debajo de la original, con id nuevo.

    Args:
        definicion: definición validada del panel.
        pieza_id: pieza a duplicar.

    Returns:
        Definición nueva validada, sin solapes.

    Raises:
        ValueError: si la pieza no está o el panel está lleno.
    """
    nueva = copy.deepcopy(definicion)
    original = next((p for p in nueva["piezas"] if p["id"] == pieza_id), None)
    if original is None:
        raise _error("Esa pieza ya no está en el panel.")
    if len(nueva["piezas"]) >= MAX_PIEZAS_PANEL:
        raise _error(
            f"El panel ya tiene {MAX_PIEZAS_PANEL} piezas, el máximo "
            "de una pantalla: quita una o parte el panel en otro "
            "panel nuevo antes de duplicar. El porqué está en "
            "«Qué promete ETLMaster», en Ajustes y ayuda.")
    copia = copy.deepcopy(original)
    copia["id"] = f"{original['id'][:64]}-copia-{uuid.uuid4().hex[:8]}"[:80]
    copia["titulo"] = f"{original['titulo']} (copia)"[:200]
    copia["bloqueada"] = False
    # La copia nace en el primer hueco libre (debajo de la original si
    # cabe, si no donde quepa) sin empujar a las demás: duplicar no
    # puede descolocar el mapa que la persona ya compuso.
    copia["posicion"] = _hueco_libre(nueva["piezas"], original["posicion"])
    nueva["piezas"].append(copia)
    return validar_definicion(nueva)


def _hueco_libre(piezas: list[dict[str, Any]], preferida: dict[str, int]) -> dict[str, int]:
    ancho, alto = preferida["ancho"], preferida["alto"]
    candidatas = [
        {**preferida, "y": preferida["y"] + alto},
        {**preferida, "x": min(preferida["x"] + ancho, COLUMNAS_REJILLA - ancho)},
    ]
    fondo = max((p["posicion"]["y"] + p["posicion"]["alto"] for p in piezas), default=0)
    for y in range(fondo + alto + 1):
        for x in range(COLUMNAS_REJILLA - ancho + 1):
            candidatas.append({"x": x, "y": y, "ancho": ancho, "alto": alto})
    for candidata in candidatas:
        if not any(_solapan(candidata, p["posicion"]) for p in piezas):
            return candidata
    return {"x": 0, "y": fondo, "ancho": ancho, "alto": alto}


def compactar_definicion(definicion: dict[str, Any]) -> dict[str, Any]:
    """Sube las piezas libres hasta cerrar los huecos verticales.

    Al quitar una pieza, lo que la duplicación o el borrado empujó
    hacia abajo vuelve a su sitio en vez de dejar un vacío en mitad
    del mapa. Las bloqueadas no se mueven y actúan de suelo.
    """
    nueva = copy.deepcopy(definicion)
    colocadas: list[dict[str, int]] = []
    for pieza in sorted(
        nueva["piezas"],
        key=lambda p: (not p.get("bloqueada"), p["posicion"]["y"], p["posicion"]["x"], p["id"]),
    ):
        posicion = dict(pieza["posicion"])
        if not pieza.get("bloqueada"):
            while posicion["y"] > 0 and not any(
                _solapan({**posicion, "y": posicion["y"] - 1}, otra) for otra in colocadas
            ):
                posicion["y"] -= 1
        pieza["posicion"] = posicion
        colocadas.append(posicion)
    return validar_definicion(nueva)


_TITULOS_GENERICOS = {
    "indicador": "Cifra importante",
    "grafico": "Cómo va en el tiempo",
    "tabla": "Detalle",
    "flujo": "Mapa de flujo",
    "texto": "Conclusión",
    "alerta": "Que me avise",
    "filtro": "Filtro",
}


def definicion_para_otro_proyecto(definicion: dict[str, Any]) -> dict[str, Any]:
    """Copia de la composición para otro proyecto, sin contenido ajeno.

    Solo viaja la composición (posiciones, tamaños, modo, zoom y el
    esqueleto de los filtros): ningún título, cifra, conclusión,
    opción ni selección del origen. Los títulos se sustituyen por
    genéricos por tipo —un título puede llevar la cifra o el cliente
    dentro— y los filtros quedan sin opciones ni selección, para
    rellenarlos con los datos del destino.

    Args:
        definicion: definición validada del panel origen.

    Returns:
        Definición validada lista para guardar en el destino.
    """
    nueva = copy.deepcopy(definicion)
    # Ni la salida de origen ni la memoria del arranque viajan.
    nueva.pop("arranque", None)
    for indice, pieza in enumerate(nueva["piezas"]):
        # Ni el id viaja: un id podría llevar un dato dentro.
        pieza["id"] = f"pieza-{indice + 1}"
        tipo_original = pieza["tipo"]
        pieza["titulo"] = f"{_TITULOS_GENERICOS.get(tipo_original, 'Pieza')} {indice + 1}"
        pieza["tipo"] = "texto"
        pieza["datos"] = {
            "texto": "Pieza copiada de otro proyecto sin su contenido: "
            "enlázala aquí con «Añadir una pieza» o escribe su "
            "contenido para este proyecto."
        }
        pieza["opciones"] = {}
        pieza["informe_id"] = None
        pieza["bloqueada"] = False
    filtros = []
    for indice, filtro in enumerate(nueva.get("filtros") or []):
        datos = filtro.get("datos") or {}
        tipo_filtro = datos.get("tipo_filtro")
        if tipo_filtro not in ("periodo", "categoria", "rango"):
            tipo_filtro = "periodo"
        # Esqueleto sin datos del origen: se conserva el tipo de
        # filtro, pero opciones, límites y selección nacen genéricos
        # o vacíos para rellenarlos con los datos del destino.
        if tipo_filtro == "periodo":
            datos_nuevos: dict[str, Any] = {
                "tipo_filtro": "periodo",
                "opciones": [
                    {"valor": "30d", "etiqueta": "Últimos 30 días"},
                    {"valor": "mes", "etiqueta": "Este mes"},
                    {"valor": "trimestre", "etiqueta": "Este trimestre"},
                ],
                "seleccion": None,
                "afectadas": [],
            }
        elif tipo_filtro == "rango":
            datos_nuevos = {
                "tipo_filtro": "rango",
                "opciones": [],
                "seleccion": None,
                "minimo": 0,
                "maximo": 100,
                "paso": None,
                "afectadas": [],
            }
        else:
            datos_nuevos = {
                "tipo_filtro": "categoria",
                "opciones": [{"valor": "sin-opciones", "etiqueta": "Sin opciones todavía"}],
                "seleccion": None,
                "afectadas": [],
            }
        filtros.append(
            {
                "id": f"filtro-{indice + 1}",
                "tipo": "filtro",
                "titulo": f"Filtro {indice + 1}",
                "posicion": filtro["posicion"],
                "bloqueada": False,
                "informe_id": None,
                "datos": datos_nuevos,
                "opciones": {},
            }
        )
    nueva["filtros"] = filtros
    return validar_definicion(nueva)
