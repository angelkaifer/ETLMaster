"""Código R de los gráficos: series, mapas y paneles."""

import math
from typing import Any

from etlmaster.dashboard.informes import nombre_columna_medida
from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import Columna, Tabla, es_vacio, etiqueta_canonica

from .catalogo_base import (
    _POR_ID,
    NOMBRES_TIPO_GRAFICO,
    TIPOS_ESTADISTICOS,
    TIPOS_GRAFICO,
    TIPOS_GRAFICO_CON_GRUPO,
    _decimal_param,
)
from .codigo_r_generado import codigo_r_generado
from .ejecucion_entrada import (
    _clave_orden_grupo,
    _columna_o_error,
    _entrada_tabla,
    _numeros_de,
    _resultado_base,
)
from .grafo import (
    ErrorPiezaBanco,
    _normalizar,
    _tabla_a_dict,
    campo_base_agrupar,
    campo_medida_agrupar,
    campos_agrupar,
    codigo_r_editado_de,
    formatear_numero_es,
    medida_agrupar,
    semilla_de,
)


def _tabla_agrupar_tocado_con_nombres(pieza: PiezaBanco, tabla: Any) -> Any:
    """Cabeceras de la pieza en el resultado de su código tocado.

    El código generado antiguo de «Agrupar y resumir» dejaba las
    cabeceras crudas de R (``Group.1``/``x`` al sumar, ``Var1``/
    ``Freq`` al contar, ``grupo``/``valor`` en porcentajes) y el
    grupo vacío como «sin valor»: tocar un comentario cambiaba la
    tabla canal/importe por otra. Si la tabla que devuelve el
    código tocado trae exactamente esas cabeceras crudas, se
    renombran a las de la pieza (campos de agrupación y medida,
    p. ej. canal y total de importe) y el grupo vacío vuelve a
    hueco, que se ve «—»; el «sin valor» escrito en los datos
    vuelve a su texto. Cualquier otra tabla del código de la
    persona queda tal cual la dejó.
    """
    if pieza.tipo != "agrupar_resumir" or not isinstance(tabla, dict):
        return tabla
    campos = campos_agrupar(pieza)
    if not campos:
        return tabla
    medida = medida_agrupar(pieza)
    campo_medida = campo_medida_agrupar(pieza)
    campo_base = campo_base_agrupar(pieza)
    try:
        nombre_medida = nombre_columna_medida(
            medida,
            None if medida == "contar" else campo_medida,
            campo_base if medida in ("porcentaje", "media_ponderada") else None,
        )
    except ValueError:
        return tabla
    nombres = [str(columna.get("nombre") or "") for columna in tabla.get("columnas") or []]
    crudos = [
        [f"Group.{i}" for i in range(1, len(campos) + 1)] + ["x"],
        [f"Var{i}" for i in range(1, len(campos) + 1)] + ["Freq"],
    ]
    if len(campos) == 1:
        crudos.append(["grupo", "valor"])
    if nombres not in crudos:
        return tabla
    destino = campos + [nombre_medida]
    columnas = [
        {**columna, "nombre": destino[i]}
        for i, columna in enumerate(tabla.get("columnas") or [])
    ]
    filas = []
    for fila in tabla.get("filas") or []:
        nueva = {}
        for i, nombre in enumerate(nombres):
            valor = fila.get(nombre)
            if i < len(campos) and isinstance(valor, str):
                if valor == "sin valor":
                    valor = None
                elif valor.endswith(" (escrito así en los datos)"):
                    valor = valor[: -len(" (escrito así en los datos)")]
            nueva[destino[i]] = valor
        filas.append(nueva)
    return {**tabla, "columnas": columnas, "filas": filas}


def _ejecutar_codigo_editado(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """Ejecuta el código R tocado de una pieza, aislado a esa pieza.

    Entra una tabla (``datos``) y sale una tabla o resultado
    (``resultado``) por el control estricto de ``r_externo``. Sin R
    queda en espera en ámbar; un error de R se dice en llano y no
    tumba el resto del banco. Las cuentas dicen la verdad: entraron y
    salieron se saben; qué filas usó el código tocado no se sabe y no
    se inventa.
    """
    tabla = _entrada_tabla(entradas, pieza)
    semilla = semilla_de(pieza)
    propio = pieza.tipo == "mi_codigo_r"
    codigo = codigo_r_editado_de(pieza)
    if propio and not codigo.strip():
        codigo = codigo_r_generado(pieza)
    etiqueta = "mi código R" if propio else "código tocado"
    motor_r = contexto.get("motor_r")
    ejecutar = getattr(motor_r, "ejecutar_codigo_banco", None)
    if ejecutar is None:
        parcial = _resultado_base("tabla", f"{etiqueta} · {pieza.nombre}")
        parcial["codigo_tocado"] = True
        parcial["codigo_propio"] = propio
        parcial["espera_r"] = True
        parcial["sin_contraste_r"] = True
        parcial["semilla"] = semilla
        parcial["filas_entrada"] = len(tabla.filas)
        parcial["filas_usadas"] = None
        parcial["ausentes"] = None
        parcial["avisos"] = [
            (
                "Paso avanzado · Mi código R: sin R no se puede ejecutar. "
                "R no viene incluido: descarga la última versión "
                "desde el enlace oficial de CRAN de este aviso, "
                "instálala y pulsa «Comprobar R»; "
                "el resto funciona perfecto sin R."
                if propio
                else "Esta pieza lleva código R tocado por ti y sin R no se puede "
                "ejecutar. Puedes volver al código generado o descargar la "
                "última versión de R desde el enlace oficial de CRAN de "
                "este aviso, instalarla y pulsar «Comprobar R»; el resto funciona perfecto "
                "sin R."
            )
        ]
        raise ErrorPiezaBanco(
            f"En espera: falta R para ejecutar {etiqueta} de esta "
            "pieza; el resto funciona perfecto sin R. Descarga la "
            "última versión de R desde el enlace oficial de CRAN de "
            "este aviso, instálala y pulsa «Comprobar R».",
            datos=parcial,
        )
    try:
        generado = getattr(motor_r, "ejecutar_codigo_generado_banco", None)
        if pieza.tipo in TIPOS_ESTADISTICOS and callable(generado):
            # El código tocado de una pieza puede seguir usando
            # su paquete del catálogo cerrado (survival, MASS…): sin
            # esto, tocar una línea lo hacía inejecutable.
            paquetes = [
                trozo.strip().split()[0]
                for trozo in str(_POR_ID[pieza.tipo].get("paquete") or "")
                .replace("+", ",")
                .split(",")
                if trozo.strip()
            ]
            salida = generado(tabla, codigo, semilla, paquetes)
        else:
            salida = ejecutar(tabla, codigo, semilla)
    except ValueError as error:
        parcial = _resultado_base("tabla", f"{etiqueta} · {pieza.nombre}")
        parcial["codigo_tocado"] = True
        parcial["codigo_propio"] = propio
        parcial["espera_r"] = "R no encontrado" in str(error)
        parcial["sin_contraste_r"] = parcial["espera_r"]
        parcial["semilla"] = semilla
        parcial["filas_entrada"] = len(tabla.filas)
        parcial["filas_usadas"] = None
        parcial["ausentes"] = None
        parcial["avisos"] = [
            "El fallo queda en esta pieza: revisa tu código R o deshaz "
            "el cambio"
            + ("." if propio else " o vuelve al código generado.")
            + " El resto del banco sigue igual."
        ]
        raise ErrorPiezaBanco(str(error), datos=parcial) from None
    resultado = _resultado_base(
        "tabla", f"{etiqueta} · {len(salida.get('tabla', {}).get('filas') or [])} filas"
    )
    resultado["tabla"] = _tabla_agrupar_tocado_con_nombres(
        pieza, salida.get("tabla")
    )
    resultado["cifra"] = salida.get("cifra")
    resultado["texto"] = salida.get("texto")
    resultado["codigo_tocado"] = True
    resultado["codigo_propio"] = propio
    resultado["semilla"] = semilla
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len((salida.get("tabla") or {}).get("filas") or [])
    resultado["filas_usadas"] = None
    resultado["ausentes"] = None
    resultado["avisos"] = [
        (
            f"Paso avanzado · Mi código R, ejecutado con semilla {semilla}: "
            if propio
            else f"Código tocado por ti, ejecutado con semilla {semilla}: "
        )
        + f"entraron {len(tabla.filas)} filas y salieron "
        f"{resultado['filas_salida']}. Qué filas usó tu código por "
        "dentro no se sabe desde fuera y no se inventa; míralo en tu "
        "código si necesitas esa cuenta."
    ]
    resultado["supuestos"] = [
        (
            "Resultado de tu código R propio: la pieza está marcada "
            "como paso avanzado y «volver a la plantilla» siempre está "
            "disponible."
            if propio
            else "Resultado de código R tocado: la pieza está marcada como tal y "
            "«volver al código generado» siempre está disponible."
        )
    ]
    return resultado


def _filas_categoria_valor(
    tabla: Tabla,
    columna_x: Columna,
    columna_y: Columna,
    columna_grupo: Columna | None,
) -> tuple[list[dict[str, Any]], int, dict[str, int]]:
    """Filas (categoría, valor, grupo) utilizables, ausentes contados.

    La categoría y el grupo se etiquetan según el tipo de su columna
    (la misma fecha en dos escrituras es una sola categoría); el
    vacío queda fuera y contado, como en el gráfico de barras. Un
    valor no vacío que no es número bloquea sin gráfico, como en el
    resto del banco.
    """
    pares_y, ausentes_y = _numeros_de(tabla, columna_y)
    registro_x: dict = {}
    registro_grupo: dict = {}
    filas: list[dict[str, Any]] = []
    ausentes_x = 0
    ausentes_grupo = 0
    for fila, numero_y in pares_y:
        if es_vacio(fila.get(columna_x.nombre)):
            ausentes_x += 1
            continue
        grupo = None
        if columna_grupo is not None:
            if es_vacio(fila.get(columna_grupo.nombre)):
                ausentes_grupo += 1
                continue
            grupo = etiqueta_canonica(
                fila.get(columna_grupo.nombre), columna_grupo.tipo, registro_grupo
            )
        filas.append(
            {
                "categoria": etiqueta_canonica(
                    fila.get(columna_x.nombre), columna_x.tipo, registro_x
                ),
                "valor": numero_y,
                "grupo": grupo,
            }
        )
    ausentes = ausentes_y + ausentes_x + ausentes_grupo
    detalle = {"y": ausentes_y, "x": ausentes_x, "grupo": ausentes_grupo}
    return filas, ausentes, detalle


def _sumar_por(filas: list[dict], claves: tuple[str, ...]) -> list[dict[str, Any]]:
    """Suma el valor por combinación de claves, orden de llegada."""
    orden: list[tuple] = []
    sumas: dict[tuple, list[float]] = {}
    cuentas: dict[tuple, int] = {}
    for fila in filas:
        clave = tuple(fila[clave_] for clave_ in claves)
        if clave not in sumas:
            orden.append(clave)
            sumas[clave] = []
            cuentas[clave] = 0
        sumas[clave].append(fila["valor"])
        cuentas[clave] += 1
    salida = []
    for clave in orden:
        entrada = dict(zip(claves, clave, strict=True))
        entrada["valor"] = math.fsum(sumas[clave])
        entrada["filas"] = cuentas[clave]
        salida.append(entrada)
    return salida


def _resultado_grafico_nuevo(
    pieza: PiezaBanco,
    tabla: Tabla,
    tipo: str,
    columna_x: Columna,
    columna_y: Columna,
    columna_grupo: Columna | None,
    columnas_tabla: tuple[Columna, ...],
    filas_tabla: list[dict],
    grafico_extra: dict[str, Any],
    puntos: list[dict],
    usadas: int,
    ausentes: int,
    detalle_ausentes: dict[str, int],
    supuestos: list[str],
    avisos: list[str],
) -> dict:
    """Resultado común de los tipos nuevos: gráfico + tabla exacta.

    El gráfico lleva ``tipo`` y ``puntos`` como los de siempre (la
    aptitud para dashboard y la tabla exacta no cambian) más los
    datos propios de cada tipo (porciones, series, celdas…) para que
    el dibujo SVG los pinte sin recalcular nada.
    """
    nombre = NOMBRES_TIPO_GRAFICO.get(tipo, tipo)
    resultado = _resultado_base("grafico", f"gráfico de {nombre} · {len(puntos)} puntos")
    resultado["tabla"] = _tabla_a_dict(Tabla(columnas_tabla, filas_tabla))
    grafico = {
        "tipo": tipo,
        "columna_x": columna_x.nombre,
        "columna_y": columna_y.nombre,
        "puntos": puntos,
    }
    if columna_grupo is not None:
        grafico["columna_grupo"] = columna_grupo.nombre
    grafico.update(grafico_extra)
    resultado["grafico"] = grafico
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_tabla)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    if ausentes:
        partes = []
        if detalle_ausentes.get("y"):
            partes.append(f"{detalle_ausentes['y']} sin «{columna_y.nombre}»")
        if detalle_ausentes.get("x"):
            partes.append(f"{detalle_ausentes['x']} sin «{columna_x.nombre}»")
        if detalle_ausentes.get("grupo") and columna_grupo is not None:
            partes.append(f"{detalle_ausentes['grupo']} sin «{columna_grupo.nombre}»")
        avisos = [
            f"El gráfico usa {usadas} de {len(tabla.filas)} filas: "
            f"{ausentes} quedan fuera por valor vacío ({', '.join(partes)}). "
            "La tabla exacta lleva solo lo dibujado."
        ] + avisos
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas: {usadas}; "
        f"fuera por valor vacío: {ausentes}."
    ] + supuestos
    return resultado


def _ejecutar_grafico_presentacion(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Tipos de presentación nuevos de «Gráfico», en vivo y sin R.

    Tarta/rosquilla, pirámide, área, embudo, cascada, mapa de calor,
    barras horizontales y barras apiladas/agrupadas. Donde una
    categoría se repite, el valor se suma y se declara (tarta,
    pirámide, mapa de calor, apiladas/agrupadas); donde manda el
    orden de llegada (área, embudo, cascada, horizontales) cada fila
    es un paso, como en línea y barras. Cada tipo lleva su tabla
    exacta detrás con las cifras dibujadas.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    tipo = str(parametros.get("tipo_grafico") or "barras")
    if tipo not in TIPOS_GRAFICO:
        raise ErrorPiezaBanco(
            f"El tipo de gráfico «{tipo}» no existe. Elige uno de: "
            + ", ".join(NOMBRES_TIPO_GRAFICO[t] for t in TIPOS_GRAFICO)
            + "."
        )
    columna_x = _columna_o_error(tabla, str(parametros.get("columna_x") or ""), pieza)
    columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
    columna_grupo = None
    if tipo in TIPOS_GRAFICO_CON_GRUPO:
        columna_grupo = _columna_o_error(tabla, str(parametros.get("columna_grupo") or ""), pieza)
    filas, ausentes, detalle = _filas_categoria_valor(tabla, columna_x, columna_y, columna_grupo)
    usadas = len(filas)
    if not filas:
        raise ErrorPiezaBanco(
            "No hay nada que dibujar: ninguna fila trae a la vez "
            f"«{columna_x.nombre}» y un valor en «{columna_y.nombre}»"
            + (f" y grupo en «{columna_grupo.nombre}»" if columna_grupo else "")
            + ". Revisa la pieza anterior o elige otras columnas."
        )
    nombre = NOMBRES_TIPO_GRAFICO[tipo]

    if tipo in ("area", "barras_horizontales", "embudo", "cascada"):
        avisos: list[str] = []
        supuestos: list[str] = []
        if tipo == "embudo":
            negativos = [f for f in filas if f["valor"] < 0]
            if negativos:
                raise ErrorPiezaBanco(
                    "El embudo no admite valores negativos: "
                    f"{len(negativos)} {'paso vale' if len(negativos) == 1 else 'pasos valen'} "
                    "menos que cero y un embudo cuenta cuántos quedan en "
                    "cada paso. Revisa «" + columna_y.nombre + "» o usa barras."
                )
            if filas[0]["valor"] == 0:
                raise ErrorPiezaBanco(
                    "El primer paso del embudo vale cero, así que no hay "
                    "conversión que repartir. Revisa el orden de las filas "
                    "o elige otras columnas."
                )
            if any(filas[i]["valor"] > filas[i - 1]["valor"] for i in range(1, len(filas))):
                avisos.append(
                    "Ojo: algún paso tiene más que el anterior; en un "
                    "embudo eso suele ser un orden cambiado o pasos que "
                    "no son la misma cohorte. Se dibuja tal cual llega."
                )
            primero = filas[0]["valor"]
            filas_tabla = []
            puntos = []
            for i, fila in enumerate(filas):
                anterior = filas[i - 1]["valor"] if i else None
                conversion = 100.0 * fila["valor"] / anterior if anterior not in (None, 0) else None
                del_primero = 100.0 * fila["valor"] / primero
                filas_tabla.append(
                    {
                        columna_x.nombre: fila["categoria"],
                        columna_y.nombre: _normalizar(fila["valor"]),
                        "porcentaje del primer paso": _normalizar(del_primero),
                        "conversión desde el paso anterior (%)": (
                            _normalizar(conversion) if conversion is not None else None
                        ),
                    }
                )
                puntos.append(
                    {
                        "x": fila["categoria"],
                        "y": _normalizar(fila["valor"]),
                        "porcentaje_del_primero": _normalizar(del_primero),
                        "conversion_anterior": (
                            _normalizar(conversion) if conversion is not None else None
                        ),
                    }
                )
            supuestos.append(
                "Cada fila es un paso en el orden que llega; el "
                "porcentaje reparte el primer paso y la conversión "
                "compara con el paso anterior."
            )
            return _resultado_grafico_nuevo(
                pieza,
                tabla,
                tipo,
                columna_x,
                columna_y,
                None,
                (
                    Columna(columna_x.nombre, "texto"),
                    Columna(columna_y.nombre, "numero"),
                    Columna("porcentaje del primer paso", "numero"),
                    Columna("conversión desde el paso anterior (%)", "numero"),
                ),
                filas_tabla,
                {"pasos": puntos},
                puntos,
                usadas,
                ausentes,
                detalle,
                supuestos,
                avisos,
            )
        if tipo == "cascada":
            acumulado = 0.0
            filas_tabla = []
            puntos = []
            for fila in filas:
                desde = acumulado
                acumulado += fila["valor"]
                filas_tabla.append(
                    {
                        columna_x.nombre: fila["categoria"],
                        "cambio": _normalizar(fila["valor"]),
                        "desde": _normalizar(desde),
                        "acumulado": _normalizar(acumulado),
                    }
                )
                puntos.append(
                    {
                        "x": fila["categoria"],
                        "y": _normalizar(fila["valor"]),
                        "desde": _normalizar(desde),
                        "hasta": _normalizar(acumulado),
                        "acumulado": _normalizar(acumulado),
                    }
                )
            supuestos.append(
                "Cada fila es un cambio (+/−) en el orden que llega; "
                "cada barra va del acumulado anterior al nuevo, y el "
                "acumulado final es la suma de todos los cambios: "
                f"{formatear_numero_es(_normalizar(acumulado))}."
            )
            return _resultado_grafico_nuevo(
                pieza,
                tabla,
                tipo,
                columna_x,
                columna_y,
                None,
                (
                    Columna(columna_x.nombre, "texto"),
                    Columna("cambio", "numero"),
                    Columna("desde", "numero"),
                    Columna("acumulado", "numero"),
                ),
                filas_tabla,
                {"pasos": puntos},
                puntos,
                usadas,
                ausentes,
                detalle,
                supuestos,
                avisos,
            )
        # área y barras horizontales: una fila, un punto, orden de llegada.
        puntos = [{"x": fila["categoria"], "y": _normalizar(fila["valor"])} for fila in filas]
        filas_tabla = [
            {columna_x.nombre: punto["x"], columna_y.nombre: punto["y"]} for punto in puntos
        ]
        supuestos.append(
            "Se dibuja en el orden que llega la tabla, sin reordenar "
            "en silencio; si una categoría se repite, sale repetida "
            "(agrupa antes con «Agrupar y resumir» si quieres sumarla)."
            if tipo == "area"
            else "Barras tumbadas en el orden que llega la tabla: "
            "cómodas cuando las etiquetas son largas."
        )
        extra: dict[str, Any] = (
            {"relleno": True} if tipo == "area" else {"orientacion": "horizontal"}
        )
        return _resultado_grafico_nuevo(
            pieza,
            tabla,
            tipo,
            columna_x,
            columna_y,
            None,
            (Columna(columna_x.nombre, "texto"), Columna(columna_y.nombre, "numero")),
            filas_tabla,
            extra,
            puntos,
            usadas,
            ausentes,
            detalle,
            supuestos,
            avisos,
        )

    if tipo in ("tarta", "rosquilla"):
        agregadas = _sumar_por(filas, ("categoria",))
        negativas = [a for a in agregadas if a["valor"] < 0]
        total = math.fsum(a["valor"] for a in agregadas)
        if negativas or total <= 0:
            # Sin tarta falsa y sin tarjeta muda: el resultado
            # lleva la lista con sus cifras exactas y el aviso
            # en llano; el Dashboard la enseña como lista.
            if negativas:
                nombres = ", ".join(
                    f"«{a['categoria']}»" for a in negativas[:5])
                aviso = (
                    f"La {nombre} no admite valores negativos "
                    f"({nombres} suma menos que cero): una porción "
                    "no puede ser negativa. Se enseña la lista con "
                    "sus cifras exactas; usa barras, que sí enseñan "
                    "el signo.")
            else:
                aviso = (
                    f"La {nombre} suma cero: no hay total que "
                    "repartir en porciones. Se enseña la lista con "
                    "sus cifras exactas.")
            filas_lista = [
                {columna_x.nombre: a["categoria"],
                 columna_y.nombre: _normalizar(a["valor"])}
                for a in agregadas]
            puntos_lista = [
                {"x": a["categoria"], "y": _normalizar(a["valor"]),
                 "etiqueta": a["categoria"]}
                for a in agregadas]
            return _resultado_grafico_nuevo(
                pieza, tabla, tipo, columna_x, columna_y, None,
                (Columna(columna_x.nombre, "texto"),
                 Columna(columna_y.nombre, "numero")),
                filas_lista,
                {"porciones": puntos_lista,
                 "total": _normalizar(total),
                 "sin_tarta": aviso,
                 "hueco_central": 0.55 if tipo == "rosquilla" else 0},
                puntos_lista, usadas, ausentes, detalle,
                ["Sin porciones: no hay porcentaje ni ángulo que "
                 "repartir; las cifras van tal cual salieron."],
                [aviso],
            )
        umbral = _decimal_param(parametros, "umbral_otras_pct", 0.0)
        avisos = []
        porciones = []
        otras: list[dict] = []
        for agregada in agregadas:
            porcentaje = 100.0 * agregada["valor"] / total
            if umbral > 0 and porcentaje < umbral and len(agregadas) > 1:
                otras.append(agregada)
            else:
                porciones.append({**agregada, "porcentaje": porcentaje})
        if otras and porciones:
            valor_otras = math.fsum(a["valor"] for a in otras)
            porciones.append(
                {
                    "categoria": "Otras",
                    "valor": valor_otras,
                    "filas": sum(a["filas"] for a in otras),
                    "porcentaje": 100.0 * valor_otras / total,
                }
            )
            avisos.append(
                f"«Otras» junta {len(otras)} "
                f"{'categoría' if len(otras) == 1 else 'categorías'} por debajo del "
                f"{formatear_numero_es(_normalizar(umbral))} % ("
                + ", ".join(f"«{a['categoria']}»" for a in otras)
                + "); su valor sumado va en la tabla exacta."
            )
        elif otras:
            # Todas bajo el corte: juntarlas en una sola porción del
            # 100 % no dice nada; se enseñan todas y se declara.
            porciones = [{**a, "porcentaje": 100.0 * a["valor"] / total} for a in agregadas]
            avisos.append(
                "Todas las porciones quedan por debajo del corte de "
                "«Otras», así que no se junta ninguna: se enseñan todas."
            )
        if len(porciones) > 8:
            avisos.append(
                f"Ojo: {len(porciones)} porciones se leen mal en una "
                f"{nombre}; unas barras comparan mejor. Puedes juntar "
                "las pequeñas con el corte de «Otras»."
            )
        if any(a["filas"] > 1 for a in agregadas):
            avisos.append(
                "Las categorías repetidas se han sumado antes de "
                "repartir el total; la tabla exacta lleva la suma."
            )
        angulo = 0.0
        filas_tabla = []
        puntos = []
        for porcion in porciones:
            grados = 360.0 * porcion["valor"] / total
            filas_tabla.append(
                {
                    columna_x.nombre: porcion["categoria"],
                    columna_y.nombre: _normalizar(porcion["valor"]),
                    "porcentaje": _normalizar(porcion["porcentaje"]),
                    "ángulo (grados)": _normalizar(grados),
                }
            )
            puntos.append(
                {
                    "x": porcion["categoria"],
                    "y": _normalizar(porcion["valor"]),
                    "porcentaje": _normalizar(porcion["porcentaje"]),
                    "angulo_desde": _normalizar(angulo),
                    "angulo_hasta": _normalizar(angulo + grados),
                    "etiqueta": (
                        f"{porcion['categoria']} · "
                        f"{formatear_numero_es(_normalizar(porcion['porcentaje']))} %"
                    ),
                }
            )
            angulo += grados
        supuestos = [
            f"Total repartido: {formatear_numero_es(_normalizar(total))} "
            f"de «{columna_y.nombre}»; los porcentajes suman 100 y cada "
            "ángulo es su parte de 360°."
            + (" La rosquilla deja el centro libre para el total." if tipo == "rosquilla" else "")
        ]
        return _resultado_grafico_nuevo(
            pieza,
            tabla,
            tipo,
            columna_x,
            columna_y,
            None,
            (
                Columna(columna_x.nombre, "texto"),
                Columna(columna_y.nombre, "numero"),
                Columna("porcentaje", "numero"),
                Columna("ángulo (grados)", "numero"),
            ),
            filas_tabla,
            {
                "porciones": puntos,
                "total": _normalizar(total),
                "hueco_central": 0.55 if tipo == "rosquilla" else 0,
            },
            puntos,
            usadas,
            ausentes,
            detalle,
            supuestos,
            avisos,
        )

    if tipo == "piramide":
        assert columna_grupo is not None
        agregadas = _sumar_por(filas, ("categoria", "grupo"))
        grupos: list[str] = []
        for fila in filas:
            if fila["grupo"] not in grupos:
                grupos.append(fila["grupo"])
        if len(grupos) != 2:
            raise ErrorPiezaBanco(
                "La pirámide enfrenta exactamente dos grupos y en «"
                + columna_grupo.nombre
                + f"» hay {len(grupos)}"
                + (f" ({', '.join('«' + g + '»' for g in grupos[:6])})" if grupos else "")
                + ". Filtra antes a los dos que quieres enfrentar o "
                "usa barras agrupadas."
            )
        negativas = [a for a in agregadas if a["valor"] < 0]
        if negativas:
            raise ErrorPiezaBanco(
                "La pirámide no admite valores negativos: cada lado "
                "cuenta cuántos hay en su tramo. Revisa «"
                + columna_y.nombre
                + "» o usa barras agrupadas."
            )
        tramos: list[str] = []
        for fila in filas:
            if fila["categoria"] not in tramos:
                tramos.append(fila["categoria"])
        orden = str(parametros.get("orden_tramos") or "como_llegan")
        if orden == "de_menor_a_mayor":
            tramos.sort(key=lambda t: _clave_orden_grupo(t, columna_x.tipo))
        elif orden != "como_llegan":
            raise ErrorPiezaBanco(
                "Elige el orden de los tramos: como llegan en la tabla o de menor a mayor."
            )
        por_clave = {(a["categoria"], a["grupo"]): a["valor"] for a in agregadas}
        total = math.fsum(a["valor"] for a in agregadas)
        en_porcentaje = str(parametros.get("piramide_en") or "conteo") == "porcentaje"
        if en_porcentaje and total <= 0:
            raise ErrorPiezaBanco(
                "La pirámide en porcentaje suma cero: no hay total que "
                "repartir. Revisa «" + columna_y.nombre + "»."
            )
        filas_tabla = []
        puntos = []
        faltan = 0
        for tramo in tramos:
            for indice, grupo in enumerate(grupos):
                valor = por_clave.get((tramo, grupo))
                if valor is None:
                    valor = 0.0
                    faltan += 1
                porcentaje = 100.0 * valor / total if total > 0 else 0.0
                dibujado = porcentaje if en_porcentaje else valor
                filas_tabla.append(
                    {
                        columna_x.nombre: tramo,
                        columna_grupo.nombre: grupo,
                        columna_y.nombre: _normalizar(valor),
                        "porcentaje del total": _normalizar(porcentaje),
                    }
                )
                puntos.append(
                    {
                        "x": tramo,
                        # Primer grupo a la izquierda (negativo solo
                        # para dibujar; la tabla lleva el valor real).
                        "y": _normalizar(-dibujado if indice == 0 else dibujado),
                        "grupo": grupo,
                        "valor": _normalizar(valor),
                        "porcentaje": _normalizar(porcentaje),
                    }
                )
        avisos = []
        if faltan:
            combinaciones = (
                "combinación tramo × grupo no llega"
                if faltan == 1
                else "combinaciones tramo × grupo no llegan"
            )
            avisos.append(
                f"{faltan} {combinaciones} en la tabla y salen a cero "
                "en la tabla exacta, sin inventar filas."
            )
        supuestos = [
            f"«{grupos[0]}» va a la izquierda y «{grupos[1]}» a la "
            "derecha; los tramos van "
            + ("de menor a mayor." if orden == "de_menor_a_mayor" else "en el orden que llegan."),
            "El porcentaje es sobre el total de los dos grupos, para "
            "que los dos lados se comparen en la misma escala."
            if en_porcentaje
            else "Se dibuja el conteo; la tabla exacta lleva también "
            "el porcentaje sobre el total de los dos grupos.",
        ]
        return _resultado_grafico_nuevo(
            pieza,
            tabla,
            tipo,
            columna_x,
            columna_y,
            columna_grupo,
            (
                Columna(columna_x.nombre, "texto"),
                Columna(columna_grupo.nombre, "texto"),
                Columna(columna_y.nombre, "numero"),
                Columna("porcentaje del total", "numero"),
            ),
            filas_tabla,
            {"grupos": grupos, "tramos": tramos, "en": "porcentaje" if en_porcentaje else "conteo"},
            puntos,
            usadas,
            ausentes,
            detalle,
            supuestos,
            avisos,
        )

    if tipo in ("barras_apiladas", "barras_agrupadas", "mapa_calor"):
        assert columna_grupo is not None
        agregadas = _sumar_por(filas, ("categoria", "grupo"))
        categorias: list[str] = []
        grupos = []
        for fila in filas:
            if fila["categoria"] not in categorias:
                categorias.append(fila["categoria"])
            if fila["grupo"] not in grupos:
                grupos.append(fila["grupo"])
        por_clave = {(a["categoria"], a["grupo"]): a["valor"] for a in agregadas}
        filas_tabla = []
        puntos = []
        faltan = 0
        if tipo == "mapa_calor":
            valores = [a["valor"] for a in agregadas]
            minimo, maximo = min(valores), max(valores)
            rango = maximo - minimo
            for categoria in categorias:
                for grupo in grupos:
                    valor = por_clave.get((categoria, grupo))
                    if valor is None:
                        faltan += 1
                        filas_tabla.append(
                            {
                                columna_x.nombre: categoria,
                                columna_grupo.nombre: grupo,
                                columna_y.nombre: None,
                            }
                        )
                        continue
                    intensidad = (valor - minimo) / rango if rango > 0 else 0.5
                    filas_tabla.append(
                        {
                            columna_x.nombre: categoria,
                            columna_grupo.nombre: grupo,
                            columna_y.nombre: _normalizar(valor),
                        }
                    )
                    puntos.append(
                        {
                            "x": categoria,
                            "y": grupo,
                            "valor": _normalizar(valor),
                            "intensidad": _normalizar(intensidad),
                        }
                    )
            avisos = []
            if faltan:
                avisos.append(
                    f"{faltan} {'celda no llega' if faltan == 1 else 'celdas no llegan'} "
                    "en la tabla: salen vacías en la tabla exacta, no a cero."
                )
            supuestos = [
                f"El color va del mínimo ({formatear_numero_es(_normalizar(minimo))}) "
                f"al máximo ({formatear_numero_es(_normalizar(maximo))}) de "
                "las celdas que llegan; la cifra exacta va en la tabla, "
                "el color solo orienta."
            ]
            return _resultado_grafico_nuevo(
                pieza,
                tabla,
                tipo,
                columna_x,
                columna_y,
                columna_grupo,
                (
                    Columna(columna_x.nombre, "texto"),
                    Columna(columna_grupo.nombre, "texto"),
                    Columna(columna_y.nombre, "numero"),
                ),
                filas_tabla,
                {
                    "categorias": categorias,
                    "grupos": grupos,
                    "celdas": puntos,
                    "minimo": _normalizar(minimo),
                    "maximo": _normalizar(maximo),
                },
                puntos,
                usadas,
                ausentes,
                detalle,
                supuestos,
                avisos,
            )
        # Apiladas / agrupadas: serie por grupo, cero declarado si falta.
        for categoria in categorias:
            total_categoria = math.fsum(por_clave.get((categoria, grupo), 0.0) for grupo in grupos)
            for grupo in grupos:
                valor = por_clave.get((categoria, grupo))
                if valor is None:
                    valor = 0.0
                    faltan += 1
                fila_tabla = {
                    columna_x.nombre: categoria,
                    columna_grupo.nombre: grupo,
                    columna_y.nombre: _normalizar(valor),
                }
                if tipo == "barras_apiladas":
                    fila_tabla["total de la categoría"] = _normalizar(total_categoria)
                filas_tabla.append(fila_tabla)
                puntos.append(
                    {
                        "x": categoria,
                        "y": _normalizar(valor),
                        "serie": grupo,
                    }
                )
        avisos = []
        if faltan:
            combinaciones = (
                "combinación categoría × grupo no llega"
                if faltan == 1
                else "combinaciones categoría × grupo no llegan"
            )
            avisos.append(f"{faltan} {combinaciones} y salen a cero en la tabla exacta.")
        if tipo == "barras_apiladas" and any(a["valor"] < 0 for a in agregadas):
            avisos.append(
                "Ojo: hay valores negativos y apilarlos mezcla sumas y "
                "restas en la misma barra; las agrupadas enseñan cada "
                "grupo por separado."
            )
        supuestos = [
            "Cada categoría suma sus grupos en una barra; el total de "
            "cada categoría va en la tabla exacta."
            if tipo == "barras_apiladas"
            else "Una barra por grupo dentro de cada categoría, en el "
            "orden que llegan categorías y grupos."
        ]
        columnas_tabla = (
            Columna(columna_x.nombre, "texto"),
            Columna(columna_grupo.nombre, "texto"),
            Columna(columna_y.nombre, "numero"),
        ) + ((Columna("total de la categoría", "numero"),) if tipo == "barras_apiladas" else ())
        return _resultado_grafico_nuevo(
            pieza,
            tabla,
            tipo,
            columna_x,
            columna_y,
            columna_grupo,
            columnas_tabla,
            filas_tabla,
            {"categorias": categorias, "series": grupos},
            puntos,
            usadas,
            ausentes,
            detalle,
            supuestos,
            avisos,
        )
    raise ErrorPiezaBanco(
        f"El tipo de gráfico «{tipo}» no existe. Elige uno de: "
        + ", ".join(NOMBRES_TIPO_GRAFICO[t] for t in TIPOS_GRAFICO)
        + "."
    )
