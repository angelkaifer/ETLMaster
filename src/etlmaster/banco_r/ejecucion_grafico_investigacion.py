"""Gráficos de investigación del banco R, en vivo y sin R."""

import math
import statistics
from typing import Any

from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import Columna, Tabla, es_vacio, etiqueta_canonica, etiqueta_grupo

from .ejecucion_entrada import (
    _clave_orden_grupo,
    _columna_o_error,
    _entrada_tabla,
    _numero_de,
    _numeros_de,
    _resultado_base,
)
from .ejecucion_resumir_comparar import _cuantil_tipo7, _ols, _pares_dos_columnas, _pearson
from .grafo import ErrorPiezaBanco, _normalizar, _tabla_a_dict, entero_param, formatear_numero_es


def _ejecutar_grafico_investigacion(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Gráficos de investigación, en vivo y también sin R.

    Dispersión con recta, residuos, histograma, densidad, caja por
    grupo y serie con previsión. Cada gráfico lleva detrás su tabla
    exacta (los puntos, intervalos o cajas dibujados) y las cuentas
    reconcilian: entraron = usadas + ausentes.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    tipo = str(parametros.get("tipo_investigacion") or "dispersion_recta")

    def base(resumen: str) -> dict:
        resultado = _resultado_base("grafico", resumen)
        resultado["filas_entrada"] = len(tabla.filas)
        return resultado

    if tipo in ("dispersion_recta", "residuos"):
        columna_x = _columna_o_error(tabla, str(parametros.get("columna_x") or ""), pieza)
        columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
        pares, ausentes_x, ausentes_y, ausentes_ambas = _pares_dos_columnas(
            tabla, columna_x, columna_y
        )
        ausentes = ausentes_x + ausentes_y + ausentes_ambas
        xs = [par[1] for par in pares]
        ys = [par[2] for par in pares]
        if not pares:
            raise ErrorPiezaBanco(
                "No hay puntos que dibujar: ninguna fila tiene las dos "
                f"columnas («{columna_x.nombre}» y «{columna_y.nombre}»). "
                "Revisa la pieza anterior o elige otras columnas."
            )
        avisos: list[str] = []
        if ausentes:
            avisos.append(
                f"El gráfico dibuja {len(pares)} de {len(tabla.filas)} "
                f"filas: {ausentes} quedan fuera por valor vacío "
                f"({ausentes_x} sin «{columna_x.nombre}», {ausentes_y} sin "
                f"«{columna_y.nombre}» y {ausentes_ambas} sin ninguna). "
                "La tabla exacta lleva solo los puntos dibujados."
            )
        if tipo == "residuos":
            resultado = base(f"residuos · {len(pares)} puntos")
            resultado["tabla"] = _tabla_a_dict(
                Tabla(
                    (Columna(columna_x.nombre, "numero"), Columna(columna_y.nombre, "numero")),
                    [
                        {columna_x.nombre: _normalizar(x), columna_y.nombre: _normalizar(y)}
                        for x, y in zip(xs, ys, strict=True)
                    ],
                )
            )
            resultado["grafico"] = {
                "tipo": "residuos",
                "columna_x": columna_x.nombre,
                "columna_y": columna_y.nombre,
                "puntos": [
                    {"x": _normalizar(x), "y": _normalizar(y)} for x, y in zip(xs, ys, strict=True)
                ],
                "linea_cero": True,
            }
            resultado["supuestos"] = [
                f"Filas que llegan: {len(tabla.filas)}; puntos dibujados: "
                f"{len(pares)}; fuera por valor vacío: {ausentes}.",
                "Residuos contra ajustado: sin patrón (nube alrededor del "
                "cero) es lo bueno; una curva dice que falta forma en el "
                "modelo y un embudo, que la dispersión crece con el nivel. "
                f"Media del residuo dibujado: "
                f"{formatear_numero_es(_normalizar(statistics.fmean(ys)))}.",
            ]
            resultado["avisos"] = avisos
            resultado["filas_salida"] = len(pares)
            resultado["filas_usadas"] = len(pares)
            resultado["ausentes"] = ausentes
            return resultado
        if len(pares) < 2 or len(set(xs)) == 1:
            raise ErrorPiezaBanco(
                "No hay recta que dibujar: hacen falta al menos 2 puntos "
                f"con «{columna_x.nombre}» variando. Se enseñan las cuentas.",
            )
        coeficientes = _ols([[1.0, x] for x in xs], ys)
        if coeficientes is None:
            raise ErrorPiezaBanco("No hay recta que dibujar con estos puntos.")
        intercepto, pendiente = coeficientes
        ajustados = [intercepto + pendiente * x for x in xs]
        residuos = [y - ajustado for y, ajustado in zip(ys, ajustados, strict=True)]
        nombres = {columna_x.nombre, columna_y.nombre}
        nombre_ajustado = "ajustado" if "ajustado" not in nombres else "valor ajustado"
        nombre_residuo = "residuo" if "residuo" not in nombres else "residuo de la recta"
        resultado = base(f"dispersión con recta · {len(pares)} puntos")
        resultado["tabla"] = _tabla_a_dict(
            Tabla(
                (
                    Columna(columna_x.nombre, "numero"),
                    Columna(columna_y.nombre, "numero"),
                    Columna(nombre_ajustado, "numero"),
                    Columna(nombre_residuo, "numero"),
                ),
                [
                    {
                        columna_x.nombre: _normalizar(x),
                        columna_y.nombre: _normalizar(y),
                        nombre_ajustado: _normalizar(ajustado),
                        nombre_residuo: _normalizar(residuo),
                    }
                    for x, y, ajustado, residuo in zip(xs, ys, ajustados, residuos, strict=True)
                ],
            )
        )
        resultado["grafico"] = {
            "tipo": "dispersion_recta",
            "columna_x": columna_x.nombre,
            "columna_y": columna_y.nombre,
            "puntos": [
                {"x": _normalizar(x), "y": _normalizar(y)} for x, y in zip(xs, ys, strict=True)
            ],
            "recta": {
                "pendiente": _normalizar(pendiente),
                "intercepto": _normalizar(intercepto),
                "x_min": _normalizar(min(xs)),
                "x_max": _normalizar(max(xs)),
                "y_min": _normalizar(intercepto + pendiente * min(xs)),
                "y_max": _normalizar(intercepto + pendiente * max(xs)),
            },
        }
        r_pearson = _pearson(xs, ys)
        resultado["supuestos"] = [
            f"Filas que llegan: {len(tabla.filas)}; puntos dibujados: "
            f"{len(pares)}; fuera por valor vacío: {ausentes}.",
            f"Recta de mínimos cuadrados: «{columna_y.nombre}» = "
            f"{formatear_numero_es(_normalizar(intercepto))} + "
            f"{formatear_numero_es(_normalizar(pendiente))} × "
            f"«{columna_x.nombre}»"
            + (
                f"; correlación de Pearson r = {formatear_numero_es(_normalizar(r_pearson))}."
                if r_pearson is not None
                else "."
            )
            + " La recta describe estos puntos; no prueba causa y fuera "
            "del rango dibujado extrapola sin datos que la respalden.",
        ]
        if len(pares) < 10:
            avisos.append(
                f"Ojo: solo {len(pares)} puntos; la recta puede cambiar "
                "mucho con unos pocos puntos más."
            )
        resultado["avisos"] = avisos
        resultado["filas_salida"] = len(pares)
        resultado["filas_usadas"] = len(pares)
        resultado["ausentes"] = ausentes
        return resultado

    if tipo in ("histograma", "densidad"):
        columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
        pares_y, ausentes = _numeros_de(tabla, columna_y)
        valores = [numero for _, numero in pares_y]
        if not valores:
            raise ErrorPiezaBanco(
                f"«{columna_y.nombre}» no tiene ningún valor numérico en "
                "la tabla que llega: no hay gráfico que dibujar."
            )
        avisos = []
        if ausentes:
            avisos.append(
                f"El gráfico usa {len(valores)} de {len(tabla.filas)} "
                f"filas: {ausentes} tienen «{columna_y.nombre}» vacío y "
                "quedan fuera, contadas."
            )
        if tipo == "histograma":
            intervalos_param = entero_param(pieza, "intervalos", 0) or 0
            intervalos = intervalos_param or min(50, max(1, math.ceil(math.log2(len(valores))) + 1))
            minimo, maximo = min(valores), max(valores)
            if minimo == maximo:
                intervalos = 1
                ancho = 1.0
                minimo -= 0.5
            else:
                ancho = (maximo - minimo) / intervalos
            filas = []
            puntos = []
            for i in range(intervalos):
                desde = minimo + i * ancho
                hasta = desde + ancho
                cuenta = sum(
                    1
                    for valor in valores
                    if desde <= valor < hasta or (i == intervalos - 1 and valor == hasta)
                )
                centro = (desde + hasta) / 2
                filas.append(
                    {
                        "desde": _normalizar(desde),
                        "hasta": _normalizar(hasta),
                        "centro": _normalizar(centro),
                        "filas": cuenta,
                        "porcentaje": _normalizar(100.0 * cuenta / len(valores)),
                    }
                )
                puntos.append(
                    {
                        "x": _normalizar(centro),
                        "y": cuenta,
                        "desde": _normalizar(desde),
                        "hasta": _normalizar(hasta),
                    }
                )
            resultado = base(f"histograma de {columna_y.nombre} · {intervalos} intervalos")
            resultado["tabla"] = _tabla_a_dict(
                Tabla(
                    (
                        Columna("desde", "numero"),
                        Columna("hasta", "numero"),
                        Columna("centro", "numero"),
                        Columna("filas", "entero"),
                        Columna("porcentaje", "numero"),
                    ),
                    filas,
                )
            )
            resultado["grafico"] = {
                "tipo": "histograma",
                "columna_x": columna_y.nombre,
                "columna_y": "filas",
                "puntos": puntos,
                "ancho_intervalo": _normalizar(ancho),
            }
            resultado["supuestos"] = [
                f"Filas que llegan: {len(tabla.filas)}; usadas: "
                f"{len(valores)}; fuera por «{columna_y.nombre}» vacío: "
                f"{ausentes}. El porcentaje reparte las filas usadas.",
                f"{intervalos} intervalos de ancho "
                f"{formatear_numero_es(_normalizar(ancho))}"
                + (" (automáticos, regla de Sturges)" if not intervalos_param else "")
                + ": cada intervalo incluye su «desde» y excluye su "
                "«hasta», salvo el último, que incluye el máximo. Cambiar "
                "los intervalos cambia la forma que se ve.",
            ]
            resultado["avisos"] = avisos
            resultado["filas_salida"] = intervalos
            resultado["filas_usadas"] = len(valores)
            resultado["ausentes"] = ausentes
            return resultado
        if len(valores) < 2 or statistics.pstdev(valores) == 0:
            raise ErrorPiezaBanco(
                f"No hay densidad que dibujar: «{columna_y.nombre}» "
                "necesita al menos 2 valores distintos. Mira el "
                "histograma o los descriptivos."
            )
        desviacion = statistics.stdev(valores)
        iqr = _cuantil_tipo7(valores, 0.75) - _cuantil_tipo7(valores, 0.25)
        escala = min(desviacion, iqr / 1.34) if iqr > 0 else desviacion
        ancho_banda = 0.9 * escala * len(valores) ** (-0.2) or desviacion
        desde = min(valores) - 3 * ancho_banda
        hasta = max(valores) + 3 * ancho_banda
        rejilla = [desde + (hasta - desde) * i / 63 for i in range(64)]
        densidades = [
            math.fsum(math.exp(-0.5 * ((x - valor) / ancho_banda) ** 2) for valor in valores)
            / (len(valores) * ancho_banda * math.sqrt(2 * math.pi))
            for x in rejilla
        ]
        resultado = base(f"densidad de {columna_y.nombre} · {len(valores)} filas usadas")
        resultado["tabla"] = _tabla_a_dict(
            Tabla(
                (Columna(columna_y.nombre, "numero"), Columna("densidad", "numero")),
                [
                    {columna_y.nombre: _normalizar(x), "densidad": _normalizar(d)}
                    for x, d in zip(rejilla, densidades, strict=True)
                ],
            )
        )
        resultado["grafico"] = {
            "tipo": "densidad",
            "columna_x": columna_y.nombre,
            "columna_y": "densidad",
            "puntos": [
                {"x": _normalizar(x), "y": _normalizar(d)}
                for x, d in zip(rejilla, densidades, strict=True)
            ],
        }
        resultado["supuestos"] = [
            f"Filas que llegan: {len(tabla.filas)}; usadas: "
            f"{len(valores)}; fuera por «{columna_y.nombre}» vacío: {ausentes}.",
            "Curva de densidad suavizada (núcleo gaussiano, ancho de "
            f"banda {formatear_numero_es(_normalizar(ancho_banda))}, regla "
            "de Silverman): el área bajo la curva es 1 y la altura no "
            "es un conteo. Con pocas filas la curva inventa suavidad "
            "que los datos no tienen; compárala con el histograma.",
        ]
        if len(valores) < 30:
            avisos.append(
                f"Ojo: solo {len(valores)} filas usadas; la curva de "
                "densidad con tan pocas es más suavizado que dato."
            )
        resultado["avisos"] = avisos
        resultado["filas_salida"] = len(rejilla)
        resultado["filas_usadas"] = len(valores)
        resultado["ausentes"] = ausentes
        return resultado

    if tipo == "caja_grupo":
        columna_grupo = _columna_o_error(tabla, str(parametros.get("columna_grupo") or ""), pieza)
        columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
        _numeros_de(tabla, columna_y)
        por_grupo: dict[str, list[float]] = {}
        ausentes_por_grupo: dict[str, int] = {}
        registro_cajas: dict = {}
        ausentes = 0
        for fila in tabla.filas:
            etiqueta = etiqueta_canonica(
                fila.get(columna_grupo.nombre), columna_grupo.tipo, registro_cajas
            )
            valor = fila.get(columna_y.nombre)
            if es_vacio(valor):
                ausentes += 1
                ausentes_por_grupo[etiqueta] = ausentes_por_grupo.get(etiqueta, 0) + 1
                por_grupo.setdefault(etiqueta, [])
                continue
            por_grupo.setdefault(etiqueta, []).append(_numero_de(valor, columna_y))
        usadas = sum(len(valores) for valores in por_grupo.values())
        if not usadas:
            raise ErrorPiezaBanco(
                f"«{columna_y.nombre}» no tiene ningún valor numérico en "
                "la tabla que llega: no hay cajas que dibujar."
            )
        filas = []
        cajas = []
        avisos = []
        for etiqueta in sorted(por_grupo, key=lambda e: _clave_orden_grupo(e, columna_grupo.tipo)):
            valores = por_grupo[etiqueta]
            if not valores:
                filas.append(
                    {
                        columna_grupo.nombre: etiqueta,
                        "filas usadas": 0,
                        "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                        "mínimo": None,
                        "cuartil 1": None,
                        "mediana": None,
                        "cuartil 3": None,
                        "máximo": None,
                        "atípicos": 0,
                    }
                )
                avisos.append(
                    f"El grupo «{etiqueta}» no tiene valores de "
                    f"«{columna_y.nombre}»: sale en la tabla con sus "
                    "ausentes y sin caja inventada."
                )
                continue
            q1 = _cuantil_tipo7(valores, 0.25)
            mediana = _cuantil_tipo7(valores, 0.5)
            q3 = _cuantil_tipo7(valores, 0.75)
            iqr = q3 - q1
            dentro = [v for v in valores if q1 - 1.5 * iqr <= v <= q3 + 1.5 * iqr]
            atipicos = sorted(v for v in valores if v < q1 - 1.5 * iqr or v > q3 + 1.5 * iqr)
            filas.append(
                {
                    columna_grupo.nombre: etiqueta,
                    "filas usadas": len(valores),
                    "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                    "mínimo": _normalizar(min(valores)),
                    "cuartil 1": _normalizar(q1),
                    "mediana": _normalizar(mediana),
                    "cuartil 3": _normalizar(q3),
                    "máximo": _normalizar(max(valores)),
                    "atípicos": len(atipicos),
                }
            )
            cajas.append(
                {
                    "grupo": etiqueta,
                    "minimo": _normalizar(min(dentro) if dentro else min(valores)),
                    "cuartil_1": _normalizar(q1),
                    "mediana": _normalizar(mediana),
                    "cuartil_3": _normalizar(q3),
                    "maximo": _normalizar(max(dentro) if dentro else max(valores)),
                    "atipicos": [_normalizar(v) for v in atipicos],
                    "filas": len(valores),
                }
            )
            if len(valores) < 5:
                avisos.append(
                    f"Ojo: «{etiqueta}» solo tiene {len(valores)} "
                    f"{'fila usada' if len(valores) == 1 else 'filas usadas'}; "
                    "su caja describe esas filas y poco más."
                )
        if ausentes:
            avisos.insert(
                0,
                f"Se han usado {usadas} de {len(tabla.filas)} filas: "
                f"{ausentes} tienen «{columna_y.nombre}» vacío y quedan "
                "fuera, contadas en la columna «ausentes» de su grupo.",
            )
        resultado = base(f"caja de {columna_y.nombre} por {columna_grupo.nombre}")
        resultado["tabla"] = _tabla_a_dict(
            Tabla(
                (
                    Columna(columna_grupo.nombre, "texto"),
                    Columna("filas usadas", "entero"),
                    Columna("ausentes", "entero"),
                    Columna("mínimo", "numero"),
                    Columna("cuartil 1", "numero"),
                    Columna("mediana", "numero"),
                    Columna("cuartil 3", "numero"),
                    Columna("máximo", "numero"),
                    Columna("atípicos", "entero"),
                ),
                filas,
            )
        )
        resultado["grafico"] = {
            "tipo": "caja_grupo",
            "columna_x": columna_grupo.nombre,
            "columna_y": columna_y.nombre,
            "puntos": [{"x": caja["grupo"], "y": caja["mediana"]} for caja in cajas],
            "cajas": cajas,
        }
        resultado["supuestos"] = [
            f"Filas que llegan: {len(tabla.filas)}; usadas: {usadas}; "
            f"fuera por «{columna_y.nombre}» vacío: {ausentes}.",
            "La caja va del cuartil 1 al 3 con la mediana dentro; los "
            "bigotes llegan al valor más lejano dentro de 1,5 veces el "
            "rango intercuartílico y lo de fuera son atípicos contados, "
            "nunca quitados. Comparar cajas no prueba causa.",
        ]
        resultado["avisos"] = avisos
        resultado["filas_salida"] = len(filas)
        resultado["filas_usadas"] = usadas
        resultado["ausentes"] = ausentes
        return resultado

    if tipo == "violin":
        columna_grupo = _columna_o_error(tabla, str(parametros.get("columna_grupo") or ""), pieza)
        columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
        _numeros_de(tabla, columna_y)
        ancho = str(parametros.get("ancho_violin") or "igual")
        if ancho not in ("igual", "proporcional_n"):
            raise ErrorPiezaBanco(
                "Elige el ancho del violín: igual para todos los grupos "
                "o proporcional a cuántas filas tiene cada uno."
            )
        por_grupo: dict[str, list[float]] = {}
        ausentes_por_grupo: dict[str, int] = {}
        registro_violin: dict = {}
        ausentes = 0
        for fila in tabla.filas:
            etiqueta = etiqueta_canonica(
                fila.get(columna_grupo.nombre), columna_grupo.tipo, registro_violin
            )
            valor = fila.get(columna_y.nombre)
            por_grupo.setdefault(etiqueta, [])
            if es_vacio(valor):
                ausentes += 1
                ausentes_por_grupo[etiqueta] = ausentes_por_grupo.get(etiqueta, 0) + 1
                continue
            por_grupo[etiqueta].append(_numero_de(valor, columna_y))
        usadas = sum(len(valores) for valores in por_grupo.values())
        if not usadas:
            raise ErrorPiezaBanco(
                f"«{columna_y.nombre}» no tiene ningún valor numérico en "
                "la tabla que llega: no hay violines que dibujar."
            )
        maximo_n = max(len(valores) for valores in por_grupo.values())
        filas = []
        violines = []
        avisos = []
        for etiqueta in sorted(por_grupo, key=lambda e: _clave_orden_grupo(e, columna_grupo.tipo)):
            valores = por_grupo[etiqueta]
            if not valores:
                filas.append(
                    {
                        columna_grupo.nombre: etiqueta,
                        "filas usadas": 0,
                        "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                        "mínimo": None,
                        "cuartil 1": None,
                        "mediana": None,
                        "cuartil 3": None,
                        "máximo": None,
                        "ancho de banda": None,
                    }
                )
                avisos.append(
                    f"El grupo «{etiqueta}» no tiene valores de "
                    f"«{columna_y.nombre}»: sale en la tabla con sus "
                    "ausentes y sin violín inventado."
                )
                continue
            q1 = _cuantil_tipo7(valores, 0.25)
            mediana = _cuantil_tipo7(valores, 0.5)
            q3 = _cuantil_tipo7(valores, 0.75)
            dibujable = len(valores) >= 2 and statistics.pstdev(valores) > 0
            ancho_banda = None
            if dibujable:
                desviacion = statistics.stdev(valores)
                iqr = q3 - q1
                escala = min(desviacion, iqr / 1.34) if iqr > 0 else desviacion
                ancho_banda = 0.9 * escala * len(valores) ** (-0.2) or desviacion
            filas.append(
                {
                    columna_grupo.nombre: etiqueta,
                    "filas usadas": len(valores),
                    "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                    "mínimo": _normalizar(min(valores)),
                    "cuartil 1": _normalizar(q1),
                    "mediana": _normalizar(mediana),
                    "cuartil 3": _normalizar(q3),
                    "máximo": _normalizar(max(valores)),
                    "ancho de banda": (
                        _normalizar(ancho_banda) if ancho_banda is not None else None
                    ),
                }
            )
            if not dibujable:
                avisos.append(
                    f"«{etiqueta}» tiene {len(valores)} "
                    f"{'fila usada' if len(valores) == 1 else 'filas usadas'}"
                    + (" y todos los valores iguales" if len(valores) >= 2 else "")
                    + ": no hay forma que suavizar, así que sale en la "
                    "tabla sin violín inventado."
                )
                continue
            assert ancho_banda is not None
            desde = min(valores) - 3 * ancho_banda
            hasta = max(valores) + 3 * ancho_banda
            rejilla = [desde + (hasta - desde) * i / 63 for i in range(64)]
            densidades = [
                math.fsum(math.exp(-0.5 * ((x - valor) / ancho_banda) ** 2) for valor in valores)
                / (len(valores) * ancho_banda * math.sqrt(2 * math.pi))
                for x in rejilla
            ]
            tope = max(densidades) or 1.0
            escala_ancho = len(valores) / maximo_n if ancho == "proporcional_n" else 1.0
            violines.append(
                {
                    "grupo": etiqueta,
                    "filas": len(valores),
                    "minimo": _normalizar(min(valores)),
                    "cuartil_1": _normalizar(q1),
                    "mediana": _normalizar(mediana),
                    "cuartil_3": _normalizar(q3),
                    "maximo": _normalizar(max(valores)),
                    "ancho_banda": _normalizar(ancho_banda),
                    "curva": [
                        {
                            "valor": _normalizar(x),
                            "densidad": _normalizar(d),
                            # Semiancho 0..1 para dibujar: forma del
                            # grupo, escalada según el ancho elegido.
                            "semiancho": _normalizar(d / tope * escala_ancho),
                        }
                        for x, d in zip(rejilla, densidades, strict=True)
                    ],
                }
            )
            if len(valores) < 10:
                avisos.append(
                    f"Ojo: «{etiqueta}» solo tiene {len(valores)} filas "
                    "usadas; su violín es más suavizado que dato y la "
                    "caja de dentro (cuartiles y mediana) dice más."
                )
        if not violines:
            raise ErrorPiezaBanco(
                "No hay violín que dibujar: cada grupo necesita al "
                "menos 2 valores distintos. Mira la caja por grupo o "
                "los descriptivos; las cuentas van en el aviso."
            )
        if ausentes:
            avisos.insert(
                0,
                f"Se han usado {usadas} de {len(tabla.filas)} filas: "
                f"{ausentes} tienen «{columna_y.nombre}» vacío y quedan "
                "fuera, contadas en la columna «ausentes» de su grupo.",
            )
        resultado = base(f"violín de {columna_y.nombre} por {columna_grupo.nombre}")
        resultado["tabla"] = _tabla_a_dict(
            Tabla(
                (
                    Columna(columna_grupo.nombre, "texto"),
                    Columna("filas usadas", "entero"),
                    Columna("ausentes", "entero"),
                    Columna("mínimo", "numero"),
                    Columna("cuartil 1", "numero"),
                    Columna("mediana", "numero"),
                    Columna("cuartil 3", "numero"),
                    Columna("máximo", "numero"),
                    Columna("ancho de banda", "numero"),
                ),
                filas,
            )
        )
        resultado["grafico"] = {
            "tipo": "violin",
            "columna_x": columna_grupo.nombre,
            "columna_y": columna_y.nombre,
            "puntos": [{"x": violin["grupo"], "y": violin["mediana"]} for violin in violines],
            "violines": violines,
            "ancho": ancho,
        }
        resultado["supuestos"] = [
            f"Filas que llegan: {len(tabla.filas)}; usadas: {usadas}; "
            f"fuera por «{columna_y.nombre}» vacío: {ausentes}.",
            "Cada violín es la densidad suavizada de su grupo (núcleo "
            "gaussiano, regla de Silverman, ancho de banda en la "
            "tabla) con la caja dentro: cuartil 1, mediana y cuartil "
            "3. El ancho es "
            + (
                "proporcional a cuántas filas tiene cada grupo."
                if ancho == "proporcional_n"
                else "el mismo para todos los grupos, tengan las filas que tengan."
            )
            + " La forma sugiere dónde se juntan los valores; no prueba causa.",
        ]
        resultado["avisos"] = avisos
        resultado["filas_salida"] = len(filas)
        resultado["filas_usadas"] = usadas
        resultado["ausentes"] = ausentes
        return resultado

    # serie_prevision: dibuja la tabla que llega (normalmente la de la
    # pieza «Serie temporal») en su orden, con banda si la trae.
    columna_x = _columna_o_error(tabla, str(parametros.get("columna_x") or ""), pieza)
    columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
    nombre_prevision = str(parametros.get("columna_prevision") or "").strip()
    nombre_min = str(parametros.get("columna_intervalo_min") or "").strip()
    nombre_max = str(parametros.get("columna_intervalo_max") or "").strip()
    columna_prevision = (
        _columna_o_error(tabla, nombre_prevision, pieza) if nombre_prevision else None
    )
    columna_min = _columna_o_error(tabla, nombre_min, pieza) if nombre_min else None
    columna_max = _columna_o_error(tabla, nombre_max, pieza) if nombre_max else None
    for columna in (columna_y, columna_prevision, columna_min, columna_max):
        if columna is not None:
            _numeros_de(tabla, columna)
    puntos = []
    banda = []
    filas_exactas = []
    usadas = 0
    for fila in tabla.filas:
        etiqueta = etiqueta_grupo(fila.get(columna_x.nombre))
        valor = fila.get(columna_y.nombre)
        prevision = fila.get(columna_prevision.nombre) if columna_prevision else None
        fila_exacta: dict[str, Any] = {columna_x.nombre: etiqueta}
        fila_exacta[columna_y.nombre] = (
            _normalizar(_numero_de(valor, columna_y))  # type: ignore[arg-type]
            if not es_vacio(valor)
            else None
        )
        if columna_prevision:
            fila_exacta[columna_prevision.nombre] = (
                _normalizar(_numero_de(prevision, columna_prevision))  # type: ignore[arg-type]
                if not es_vacio(prevision)
                else None
            )
        intervalo_min = fila.get(columna_min.nombre) if columna_min else None
        intervalo_max = fila.get(columna_max.nombre) if columna_max else None
        if columna_min:
            fila_exacta[columna_min.nombre] = (
                _normalizar(_numero_de(intervalo_min, columna_min))  # type: ignore[arg-type]
                if not es_vacio(intervalo_min)
                else None
            )
        if columna_max:
            fila_exacta[columna_max.nombre] = (
                _normalizar(_numero_de(intervalo_max, columna_max))  # type: ignore[arg-type]
                if not es_vacio(intervalo_max)
                else None
            )
        if es_vacio(valor) and es_vacio(prevision):
            continue
        usadas += 1
        filas_exactas.append(fila_exacta)
        if not es_vacio(valor):
            puntos.append(
                {
                    "x": etiqueta,
                    "y": _normalizar(_numero_de(valor, columna_y)),  # type: ignore[arg-type]
                    "serie": "valor",
                }
            )
        if not es_vacio(prevision):
            puntos.append(
                {
                    "x": etiqueta,
                    "y": _normalizar(_numero_de(prevision, columna_prevision)),  # type: ignore[arg-type]
                    "serie": "previsión",
                }
            )
            if not es_vacio(intervalo_min) and not es_vacio(intervalo_max):
                banda.append(
                    {
                        "x": etiqueta,
                        "min": _normalizar(_numero_de(intervalo_min, columna_min)),  # type: ignore[arg-type]
                        "max": _normalizar(_numero_de(intervalo_max, columna_max)),  # type: ignore[arg-type]
                    }
                )
    ausentes = len(tabla.filas) - usadas
    if not puntos:
        raise ErrorPiezaBanco(
            "No hay serie que dibujar: ninguna fila trae valor ni "
            "previsión. Conecta la pieza «Prever una serie en el tiempo» "
            "o elige otras columnas."
        )

    def _tipo_exacta(columna: Columna) -> str:
        return columna.tipo if columna.tipo in ("duracion", "porcentaje") else "numero"

    columnas_exactas = [
        Columna(columna_x.nombre, "texto"),
        Columna(columna_y.nombre, _tipo_exacta(columna_y)),
    ]
    if columna_prevision:
        columnas_exactas.append(Columna(columna_prevision.nombre, _tipo_exacta(columna_prevision)))
    if columna_min:
        columnas_exactas.append(Columna(columna_min.nombre, _tipo_exacta(columna_min)))
    if columna_max:
        columnas_exactas.append(Columna(columna_max.nombre, _tipo_exacta(columna_max)))
    resultado = base(f"serie con previsión · {len(puntos)} puntos")
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas_exactas), filas_exactas))
    resultado["grafico"] = {
        "tipo": "serie_prevision",
        "columna_x": columna_x.nombre,
        "columna_y": columna_y.nombre,
        "puntos": puntos,
        "banda": banda,
    }
    resultado["supuestos"] = [
        f"Filas que llegan: {len(tabla.filas)}; dibujadas: {usadas}; "
        f"sin valor ni previsión: {ausentes}. Se dibuja en el orden "
        "que llega la tabla, sin reordenar en silencio.",
        "La previsión y su banda vienen de la pieza anterior: suponen "
        "que el patrón sigue y no prometen acierto.",
    ]
    resultado["avisos"] = (
        [f"{ausentes} filas no traen valor ni previsión y no se dibujan; quedan contadas."]
        if ausentes
        else []
    )
    resultado["filas_salida"] = len(filas_exactas)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    return resultado
