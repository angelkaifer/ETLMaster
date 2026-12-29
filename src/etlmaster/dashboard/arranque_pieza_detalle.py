"""Cálculo de detalle, alertas y contexto de la pieza de arranque."""

from typing import Any

from etlmaster.dominio.tipos import encaja

from .arranque_base import _miles, _momento_madrid, _nombre_llano, _numero, _resumen_llegada
from .arranque_interaccion import (
    _columnas_semantica_detalle,
    _columnas_vacias_detalle,
    _orden_defecto_detalle,
)
from .arranque_receta import _nota_alcance_comparacion, _pasa_filtros, _recorte_otra_categoria
from .arranque_series import _avisos_salud
from .contrato import producir_alerta


def _pieza_detalle(
    salida,
    perfil,
    seleccion_periodo,
    filtros_extra,
    comparacion,
    rol,
    sin_comparacion,
    indices,
    indices_periodo,
    cache,
) -> dict[str, Any]:
        # Con «otra categoría» el detalle mira
        # el mismo universo que la cifra grande (el resto), o su
        # total (2.894 €) contradecía al indicador (3.713 €).
        # Con elegida guardada manda la comparación:
        # base del periodo sin filtros de la columna comparada.
        base_detalle = indices_periodo
        if comparacion and comparacion.get("columna"):
            resto_detalle = [
                f for f in (filtros_extra or [])
                if f.get("columna") != comparacion["columna"]]
            todas_base = salida.get("filas") or []
            base_detalle = [
                i for i in indices_periodo
                if not resto_detalle
                or _pasa_filtros(todas_base[i], resto_detalle, perfil)]
        indices, actual_comp_detalle = _recorte_otra_categoria(
            indices, salida, perfil, filtros_extra, comparacion,
            indices_base=base_detalle)
        # Orden por defecto por fecha: la
        # rota abría 26, 27, 27, 26 por orden de llegada.
        indices, orden_defecto = _orden_defecto_detalle(
            indices, salida, perfil)
        columnas_vacias = _columnas_vacias_detalle(indices, salida, perfil)
        columnas = [{"nombre": p["nombre"], "tipo": p["tipo"]} for p in perfil["columnas"]]
        limite = 100
        filas_detalle = []
        # Las filas que pasan periodo Y filtros (índices), no solo el
        # periodo: el detalle cuadra con la cifra filtrada.
        todas_detalle = salida.get("filas") or []
        for indice_detalle in indices[:limite]:
            fila = todas_detalle[indice_detalle]
            limpia = {}
            for columna in columnas:
                valor = fila.get(columna["nombre"])
                # La tabla del contrato exige celdas que encajen en su
                # tipo: lo que no encaja se enseña como texto solo si
                # la columna es de texto; si no, queda vacío.
                if valor is not None and columna["tipo"] == "texto" and not isinstance(valor, str):
                    valor = str(valor)
                elif (
                    valor is not None
                    and columna["tipo"] != "texto"
                    and not encaja(valor, columna["tipo"])
                ):
                    valor = None
                elif valor is not None and columna["tipo"] in (
                    "entero",
                    "numero",
                    "porcentaje",
                    "duracion",
                    "horas_decimales",
                    "minutos",
                ):
                    # Cifra guardada como texto («7.5», «0.25») viaja
                    # como número: el lienzo la formatea en español
                    # igual que el indicador, no cruda.
                    numero = _numero(valor, columna["tipo"])
                    if numero is not None:
                        valor = int(numero) if columna["tipo"] == "entero" else numero
                limpia[columna["nombre"]] = valor
            filas_detalle.append(limpia)
        total_periodo = len(indices)
        # Total de todo lo filtrado, calculado
        # aquí sobre todas las filas que pasan, no sobre las que
        # caben en pantalla: es la pieza de cuadrar las cifras.
        sumas_filtrado: dict[str, float] = {}
        for columna_perfil in perfil["columnas"]:
            if not columna_perfil.get("es_medida"):
                continue
            numeros_col = cache.get("numeros", {}).get(columna_perfil["nombre"])
            if numeros_col is None:
                continue
            valores_col = [numeros_col[i] for i in indices if numeros_col[i] is not None]
            if valores_col:
                sumas_filtrado[columna_perfil["nombre"]] = sum(valores_col)
        mostradas = len(filas_detalle)
        if not perfil.get("completo", True) and not filtros_extra:
            # Solo se guarda una muestra: el total honesto es el de
            # la salida, no el de las filas guardadas.
            total_periodo = max(total_periodo, int(perfil["num_filas"]))
        es_muestra = mostradas < total_periodo
        # La frase debe ser verdad: sin columna temporal no hay
        # periodo que nombrar, y 1 fila no son «1 filas».
        caducado = bool(sin_comparacion and "ya no existe" in sin_comparacion)
        # Con el periodo caducado se enseña todo: la frase dice «de
        # todo el periodo», nunca «del periodo» como si filtrara.
        donde = (
            "de todo el periodo"
            if caducado
            else "del periodo"
            if perfil.get("temporal")
            else "de la salida"
        )
        # Recorte declarado: si periodo o
        # filtros dejan fuera filas de la salida, la tabla lo dice
        # con las dos cifras y cómo quitar el recorte; nunca se
        # enseña 1 de 5 en silencio por el último periodo.
        num_salida = int(perfil["num_filas"])
        recortadas = (
            num_salida - total_periodo
            if perfil.get("completo", True) and total_periodo < num_salida
            else 0
        )
        if es_muestra and perfil.get("limite_modo") == "muestra":
            # La página que viaja (100) no
            # es el tamaño de la muestra declarada (1.000); las tres
            # cifras se dicen separadas y ninguna se confunde.
            filas_muestra = int(perfil.get("filas_guardadas") or 0)
            reales = int(perfil.get("limite_total_real") or num_salida)
            resumen = (
                f"Se enseñan {_miles(mostradas)} filas de la muestra "
                f"declarada de {_miles(filas_muestra)} de "
                f"{_miles(reales)} reales: no es el total.")
            if len(indices) != filas_muestra:
                resumen += (
                    f" Con el recorte puesto quedan "
                    f"{_miles(len(indices))} de la muestra.")
        elif es_muestra:
            resumen = f"Muestra de {_miles(mostradas)} de {_miles(total_periodo)} filas" + (
                " de la salida (solo se guarda una muestra): no es el total."
                if not perfil.get("completo", True)
                else f" {donde} ({_miles(num_salida)} en la salida): no es el total."
            )
            if recortadas:
                resumen += (
                    f" Los filtros puestos dejan fuera {_miles(recortadas)} de "
                    f"{_miles(num_salida)} filas de la salida."
                    if not actual_comp_detalle else
                    f" El recorte puesto deja fuera {_miles(recortadas)} de "
                    f"{_miles(num_salida)} filas de la salida."
                )
        elif recortadas and actual_comp_detalle:
            # El recorte es la comparación, no un filtro: quitar
            # filtros no devuelve las filas y decirlo sería mentir.
            resumen = (
                f"{_miles(total_periodo)} de {_miles(num_salida)} filas de la salida en la tabla: "
                f"la comparación puesta deja fuera {_miles(recortadas)}. "
                "Para verlas todas, vuelve a comparar contra el "
                "periodo anterior."
            )
        elif recortadas:
            resumen = (
                f"{_miles(total_periodo)} de {_miles(num_salida)} filas de la salida en la tabla: "
                f"los filtros puestos dejan fuera {_miles(recortadas)}. "
                "Para verlas todas, elige «Todo» en Periodo y quita "
                "los demás filtros."
            )
        elif total_periodo == 1:
            resumen = f"1 fila {donde}, en la tabla."
        elif (
            perfil.get("volumen") == "pocas"
            and perfil.get("temporal")
            and seleccion_periodo in (None, "todo", "")
        ):
            resumen = f"{_miles(total_periodo)} filas {donde}, todas en la tabla."
        else:
            resumen = f"{_miles(total_periodo)} filas {donde}, todas en la tabla."
        if caducado:
            resumen = f"{sin_comparacion.capitalize()}. {resumen}"
        if actual_comp_detalle:
            resumen += (
                f" Filas de {actual_comp_detalle}: la comparación con "
                f"otra categoría recorta el detalle como a los "
                f"indicadores, para que el total cuadre con la cifra."
            )
        for vacia in columnas_vacias:
            # Declarada, no escondida: la columna viene así
            # en las filas que miras y se enseña tal cual.
            resumen += (
                f" «{_nombre_llano(vacia['nombre'])}» viene vacía en las "
                f"{_miles(vacia['filas'])} filas que miras: se enseña "
                "declarada, no se esconde."
            )
        return {
            "avisos": [resumen] if es_muestra else [],
            "supuestos": [],
            "resumen": resumen,
            "extras": {
                "recorte": {
                    "filas_salida": int(perfil["num_filas"]),
                    "filas_filtradas": total_periodo,
                    "deja_fuera": recortadas,
                },
                "totales_filtrado": {
                    "filas": total_periodo,
                    "sumas": sumas_filtrado,
                    # Con muestra guardada el total real no se conoce:
                    # se declara, no se presenta la muestra como total.
                    "completo": bool(perfil.get("completo", True)),
                },
                "orden_defecto": orden_defecto,
                # Página ≠ muestra ≠ reales: el
                # lienzo declara con estos números, no con las filas
                # que caben en la página que viaja.
                **({"muestra_limite": {
                    "filas_muestra": int(
                        perfil.get("filas_guardadas") or 0),
                    "filas_reales": int(
                        perfil.get("limite_total_real") or num_salida),
                    "filas_pagina": mostradas,
                    "filas_muestra_miradas": len(indices),
                }} if perfil.get("limite_modo") == "muestra" else {}),
                "columnas_vacias": columnas_vacias,
                "columnas_semantica": _columnas_semantica_detalle(
                    perfil, columnas_vacias),
            },
            "cuentas": {
                "filas_entrada": total_periodo,
                "filas_salida": mostradas,
                "filas_usadas": mostradas,
                "ausentes": total_periodo - mostradas,
            },
            "cifra": None,
            "columnas": columnas,
            "filas": filas_detalle,
        }


def _pieza_alertas(
    pieza,
    salida,
    perfil,
    seleccion_periodo,
    filtros_extra,
    comparacion,
    rol,
    sin_comparacion,
) -> dict[str, Any]:
        avisos = _avisos_salud(salida, perfil, seleccion_periodo, filtros_extra)
        detalle_corto = None
        if avisos:
            nivel, mensaje, detalle = avisos[0]
            # Visible corto, entero en title/ampliada: la
            # primera frase basta para decidir; el «Además» entero
            # se queda porque nombra cada aviso restante.
            primera = detalle.split(". ")[0].rstrip(".") + "."
            if primera.startswith("No se propone ninguna pieza sobre ella"):
                primera = "No se propone ninguna pieza sobre ella."
            detalle_corto = primera
            if len(avisos) > 1:
                ademas = " Además: " + "; ".join(
                    otro[1].split(":")[0].lower() for otro in avisos[1:]
                ) + "."
                detalle += ademas
                detalle_corto += ademas
        else:
            # Verde veraz y corto: solo se nombra lo que existe; sin
            # medida no se dice que la medida está completa.
            partes = []
            if perfil.get("medida_principal"):
                partes.append(f"«{_nombre_llano(perfil['medida_principal'])}» completa")
            if perfil.get("dimension_explica"):
                partes.append(f"«{_nombre_llano(perfil['dimension_explica'])}» completa")
            # El verde no dice «al día»
            # con fuente tarde; declara la tarde y la última
            # hora buena, como cabecera y procedencia. El nivel
            # no cambia por esto solo (el aviso de tarde ya vive
            # en chip y piezas).
            tardes = [f for f in _resumen_llegada(perfil, salida)["fuentes"]
                      if f.get("tarde")]
            if tardes:
                texto_tarde = "; ".join(
                    f"«{f.get('nombre') or 'Fuente'}» llega tarde: "
                    f"última hora buena el "
                    f"{_momento_madrid(f.get('llegada_en'))}"
                    for f in tardes)
                detalle = (
                    " y ".join(partes) + f"; {texto_tarde}."
                    if partes else f"{texto_tarde.capitalize()}.")
            else:
                detalle = (
                    " y ".join(partes) + "; salida al día."
                    if partes else "La salida está al día."
                )
            nivel, mensaje = "verde", "Sin alertas en estos datos"
        if sin_comparacion and "ya no existe" in sin_comparacion:
            # La alerta no calla el caducado: sin esto el verde
            # parecería decir que el periodo elegido sigue vivo.
            detalle = f"{detalle} Periodo caducado: se enseña todo."
        if _nota_alcance_comparacion(comparacion):
            # las alertas miran la salud de la
            # salida con los filtros puestos; la comparación con
            # otra categoría no las recorta y se dice en visible.
            nota_alertas = (
                "Las alertas miran la salida con los filtros "
                "puestos: la comparación no las recorta.")
            detalle = f"{detalle} {nota_alertas}"
            if detalle_corto:
                detalle_corto = f"{detalle_corto} {nota_alertas}"
        datos_alerta = producir_alerta(
            pieza["id"],
            pieza["titulo"],
            nivel,
            mensaje,
            detalle=detalle,
            posicion=pieza["posicion"],
            opciones=pieza.get("opciones") or {},
        )["datos"]
        if detalle_corto and detalle_corto != detalle:
            datos_alerta.setdefault("extras", {})["detalle_corto"] = detalle_corto
        return datos_alerta
