"""Ejecución de las piezas de detectar: atípicos, duplicados y cambios."""

import re
from typing import Any

from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    error_valores_que_no_encajan,
    es_vacio,
    etiqueta_grupo,
    interpretar_fecha,
    interpretar_momento,
    interpretar_numero,
)

from .ejecucion_entrada import (
    _clave_grupo,
    _columna_o_error,
    _columnas_param,
    _entrada_tabla,
    _numero_de,
    _numeros_de,
    _resultado_base,
    _tipo_numerico,
)
from .ejecucion_resumir_comparar import _cuantil_tipo7
from .grafo import ErrorPiezaBanco, _normalizar, _tabla_a_dict, formatear_numero_es

# --- Resumir y detectar: piezas que nacen en el banco ------------------
# Ranking, duplicados con criterio, huecos y cambios bruscos calculan
# en vivo en el banco, como «Resumir una columna», y enseñan su código
# R generado. Ninguna borra ni corrige datos: marcan y cuentan.


def _numero_param(pieza: PiezaBanco, clave: str, defecto: float) -> float:
    valor = pieza.parametros.get(clave)
    if valor in (None, ""):
        return defecto
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        raise ErrorPiezaBanco(
            f"«{clave}» debe ser un número en «{pieza.nombre}»; "
            "revisa el campo en esta pieza."
        ) from None


def _valores_por_indice(
    filas: list[dict], columna: Columna
) -> tuple[dict[int, float], int]:
    """Valor numérico por índice de fila, con ausentes contados.

    Misma validación que ``_numeros_de``: un valor no vacío que no es
    número bloquea sin cifra. Por índice porque «filas» devuelve
    copias y la identidad del diccionario no sirve de clave.
    """
    valores: dict[int, float] = {}
    ausentes = 0
    malos: list[Any] = []
    for indice, fila in enumerate(filas):
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            ausentes += 1
            continue
        try:
            valores[indice] = _numero_de(valor, columna)
        except ValueError:
            malos.append(valor)
    if malos:
        raise ErrorPiezaBanco(
            str(error_valores_que_no_encajan(columna.nombre, malos, _tipo_numerico(columna)))
        )
    return valores, ausentes

def _ejecutar_ranking(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Ranking por grupo y primeros N, con empates dentro del corte."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_valor = _columna_o_error(
        tabla, str(parametros.get("columna_valor") or ""), pieza
    )
    columnas_grupo = [
        _columna_o_error(tabla, nombre, pieza)
        for nombre in _columnas_param(pieza, "columnas_grupo")
    ]
    cantidad = int(_numero_param(pieza, "cantidad", 10))
    if cantidad < 1:
        raise ErrorPiezaBanco("Cuántos primeros quedarse debe ser 1 o más.")
    sentido = str(parametros.get("sentido") or "mayores")
    if sentido not in ("mayores", "menores"):
        raise ErrorPiezaBanco("Di si los primeros son los valores mayores o los menores.")
    pares, ausentes = _numeros_de(tabla, columna_valor)
    grupos: dict[tuple, list[tuple[int, dict, float]]] = {}
    orden_grupos: list[tuple] = []
    for indice, (fila, valor) in enumerate(pares):
        clave = _clave_grupo(fila, columnas_grupo)
        if clave not in grupos:
            grupos[clave] = []
            orden_grupos.append(clave)
        grupos[clave].append((indice, fila, valor))
    filas_salida: list[dict] = []
    filas_fuera: list[dict] = []
    empatados_en_corte = 0
    for clave in orden_grupos:
        miembros = sorted(
            grupos[clave],
            key=lambda item: (-item[2] if sentido == "mayores" else item[2], item[0]),
        )
        total_grupo = sum(valor for _, _, valor in miembros)
        puesto = 0
        valor_anterior: float | None = None
        for posicion, (_indice, fila, valor) in enumerate(miembros, start=1):
            if valor_anterior is None or valor != valor_anterior:
                puesto = posicion
                valor_anterior = valor
            salida = dict(fila)
            salida["puesto"] = puesto
            salida["parte del total del grupo (%)"] = (
                _normalizar(100 * valor / total_grupo) if total_grupo else None
            )
            if puesto <= cantidad:
                filas_salida.append(salida)
                if posicion > cantidad:
                    empatados_en_corte += 1
            else:
                fuera = dict(fila)
                fuera["motivo del error"] = (
                    f"Quedó en el puesto {puesto} de su grupo y el ranking "
                    f"se queda con los primeros {cantidad}."
                )
                filas_fuera.append(fuera)
    for fila in tabla.filas:
        if es_vacio(fila.get(columna_valor.nombre)):
            fuera = dict(fila)
            fuera["motivo del error"] = (
                f"«{columna_valor.nombre}» está vacío: sin valor no hay puesto."
            )
            filas_fuera.append(fuera)
    columnas = list(tabla.columnas) + [
        Columna("puesto", "entero"),
        Columna("parte del total del grupo (%)", "numero"),
    ]
    resultado = _resultado_base(
        "tabla",
        f"{len(filas_salida)} filas en el ranking de {len(tabla.filas)}",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    resultado["tabla_error"] = _tabla_a_dict(
        Tabla(
            tuple(list(tabla.columnas) + [Columna("motivo del error", "texto")]),
            filas_fuera,
        )
    )
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(pares)
    resultado["ausentes"] = ausentes
    avisos = [
        f"Ranking por «{columna_valor.nombre}»"
        + (
            " dentro de cada grupo de "
            + ", ".join(f"«{c.nombre}»" for c in columnas_grupo)
            if columnas_grupo
            else " de toda la tabla"
        )
        + f": se quedan los primeros {cantidad} puestos de cada grupo; "
        "las demás filas van a la salida incorrecta con su puesto."
    ]
    if empatados_en_corte:
        avisos.append(
            f"{empatados_en_corte} fila(s) empatada(s) en el corte entran "
            "también: el corte es por puesto, no por número de filas."
        )
    if ausentes:
        avisos.append(
            f"{ausentes} fila(s) sin valor en «{columna_valor.nombre}» "
            "quedan fuera del ranking, contadas en la salida incorrecta."
        )
    resultado["avisos"] = avisos
    return resultado


def _ejecutar_duplicados_estadisticos(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Duplicados probables: misma clave y valor parecido, sin borrar."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columnas_clave = [
        _columna_o_error(tabla, nombre, pieza)
        for nombre in _columnas_param(pieza, "columnas_clave")
    ]
    if not columnas_clave:
        raise ErrorPiezaBanco(
            "Elige al menos una columna que identifique a cada uno: "
            "solo se comparan filas con la misma clave."
        )
    columna_valor = _columna_o_error(
        tabla, str(parametros.get("columna_valor") or ""), pieza
    )
    tolerancia = _numero_param(pieza, "tolerancia", 5)
    if tolerancia < 0:
        raise ErrorPiezaBanco("La tolerancia no puede ser negativa.")
    filas = tabla.filas
    valor_de, ausentes = _valores_por_indice(filas, columna_valor)
    pares = [(filas[indice], valor) for indice, valor in valor_de.items()]
    por_clave: dict[tuple, list[int]] = {}
    sin_clave = 0
    for indice, valor in valor_de.items():
        fila = filas[indice]
        if any(es_vacio(fila.get(columna.nombre)) for columna in columnas_clave):
            sin_clave += 1
            continue
        por_clave.setdefault(_clave_grupo(fila, columnas_clave), []).append(indice)
    marca: dict[int, tuple[str, int, float]] = {}
    numero_grupo = 0
    filas_marcadas = 0
    for filas_clave in por_clave.values():
        ordenadas = sorted(filas_clave, key=lambda indice: valor_de[indice])
        grupo_actual: list[int] = []
        def cerrar_grupo() -> None:
            nonlocal numero_grupo, filas_marcadas
            if len(grupo_actual) < 2:
                return
            numero_grupo += 1
            media = sum(valor_de[indice] for indice in grupo_actual) / len(grupo_actual)
            for indice in grupo_actual:
                marca[indice] = (f"D{numero_grupo}", len(grupo_actual), media)
            filas_marcadas += len(grupo_actual)
        for indice in ordenadas:
            if not grupo_actual:
                grupo_actual = [indice]
                continue
            primero = valor_de[grupo_actual[0]]
            valor = valor_de[indice]
            parecido = abs(valor - primero) <= tolerancia / 100 * max(
                abs(valor), abs(primero)
            )
            if parecido:
                grupo_actual.append(indice)
            else:
                cerrar_grupo()
                grupo_actual = [indice]
        cerrar_grupo()
    filas_salida = []
    for indice, fila in enumerate(filas):
        salida = dict(fila)
        encontrada = marca.get(indice)
        if encontrada:
            nombre_grupo, cuantos, media = encontrada
            valor = valor_de[indice]
            salida["grupo de duplicados"] = nombre_grupo
            salida["filas en el grupo"] = cuantos
            salida["valor medio del grupo"] = _normalizar(media)
            salida["diferencia con la media (%)"] = (
                _normalizar(100 * (valor - media) / media) if media else None
            )
        else:
            salida["grupo de duplicados"] = None
            salida["filas en el grupo"] = 1
            salida["valor medio del grupo"] = None
            salida["diferencia con la media (%)"] = None
        filas_salida.append(salida)
    columnas = list(tabla.columnas) + [
        Columna("grupo de duplicados", "texto"),
        Columna("filas en el grupo", "entero"),
        Columna("valor medio del grupo", "numero"),
        Columna("diferencia con la media (%)", "numero"),
    ]
    resultado = _resultado_base(
        "tabla",
        f"{numero_grupo} grupo(s) de duplicados probables en "
        f"{filas_marcadas} filas",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(pares)
    resultado["ausentes"] = ausentes
    avisos = [
        "Duplicado probable: misma clave ("
        + ", ".join(f"«{c.nombre}»" for c in columnas_clave)
        + f") y «{columna_valor.nombre}» parecido dentro del "
        f"{formatear_numero_es(_normalizar(tolerancia))} % del mayor. "
        "No se borra nada: cada grupo sale marcado para que decidas tú."
    ]
    if sin_clave:
        avisos.append(
            f"{sin_clave} fila(s) con la clave vacía no se comparan entre "
            "sí: dos filas sin clave no son el mismo duplicado."
        )
    if ausentes:
        avisos.append(
            f"{ausentes} fila(s) sin valor en «{columna_valor.nombre}» "
            "quedan sin grupo, contadas."
        )
    resultado["avisos"] = avisos
    return resultado


def _ejecutar_huecos_ausencia(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Huecos por columna (y grupo): cuántos, qué parte y qué patrón."""
    tabla = _entrada_tabla(entradas, pieza)
    elegidas = _columnas_param(pieza, "columnas")
    columnas = (
        [_columna_o_error(tabla, nombre, pieza) for nombre in elegidas]
        if elegidas
        else list(tabla.columnas)
    )
    columnas_grupo = [
        _columna_o_error(tabla, nombre, pieza)
        for nombre in _columnas_param(pieza, "columnas_grupo")
    ]
    grupos: dict[tuple, list[dict]] = {}
    orden: list[tuple] = []
    for fila in tabla.filas:
        clave = _clave_grupo(fila, columnas_grupo)
        if clave not in grupos:
            grupos[clave] = []
            orden.append(clave)
        grupos[clave].append(fila)
    if not grupos:
        grupos = {(): []}
        orden = [()]
    filas_salida = []
    total_huecos = 0
    for clave in orden:
        filas_grupo = grupos[clave]
        etiquetas = {}
        if columnas_grupo and filas_grupo:
            for columna in columnas_grupo:
                etiquetas[columna.nombre] = etiqueta_grupo(
                    filas_grupo[0].get(columna.nombre)
                )
        for columna in columnas:
            vacios = sum(1 for fila in filas_grupo if es_vacio(fila.get(columna.nombre)))
            total_huecos += vacios
            porcentaje = (
                _normalizar(100 * vacios / len(filas_grupo)) if filas_grupo else None
            )
            if not vacios:
                patron = "sin huecos"
            elif vacios == len(filas_grupo):
                patron = "toda vacía"
            elif porcentaje is not None and porcentaje >= 50:
                patron = "huecos en la mayoría"
            else:
                patron = "huecos sueltos"
            salida = dict(etiquetas)
            salida["columna"] = columna.nombre
            salida["filas"] = len(filas_grupo)
            salida["vacíos"] = vacios
            salida["vacíos (%)"] = porcentaje
            salida["patrón"] = patron
            filas_salida.append(salida)
    columnas_salida = [Columna(c.nombre, "texto") for c in columnas_grupo] + [
        Columna("columna", "texto"),
        Columna("filas", "entero"),
        Columna("vacíos", "entero"),
        Columna("vacíos (%)", "numero"),
        Columna("patrón", "texto"),
    ]
    resultado = _resultado_base(
        "tabla", f"{total_huecos} hueco(s) en {len(columnas)} columna(s)"
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas_salida), filas_salida))
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(tabla.filas)
    resultado["ausentes"] = total_huecos
    resultado["avisos"] = [
        "Un hueco es una celda vacía o sin valor. El patrón dice si los "
        "huecos son sueltos, la mayoría o la columna entera"
        + (
            ", dentro de cada grupo de "
            + ", ".join(f"«{c.nombre}»" for c in columnas_grupo)
            + ", para ver si se concentran."
            if columnas_grupo
            else "."
        )
    ]
    return resultado


def _ejecutar_cambios_bruscos(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Cambios bruscos: variación contra la fila anterior del grupo."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_tiempo = _columna_o_error(
        tabla, str(parametros.get("columna_tiempo") or ""), pieza
    )
    columna_valor = _columna_o_error(
        tabla, str(parametros.get("columna_valor") or ""), pieza
    )
    columnas_grupo = [
        _columna_o_error(tabla, nombre, pieza)
        for nombre in _columnas_param(pieza, "columnas_grupo")
    ]
    umbral = _numero_param(pieza, "umbral", 50)
    if umbral < 0:
        raise ErrorPiezaBanco("El umbral no puede ser negativo.")
    filas = tabla.filas
    valor_de, ausentes = _valores_por_indice(filas, columna_valor)
    pares = [(filas[indice], valor) for indice, valor in valor_de.items()]

    def clave_tiempo(fila: dict) -> tuple:
        crudo = fila.get(columna_tiempo.nombre)
        momento = interpretar_momento(crudo) if isinstance(crudo, str) else None
        if momento is not None:
            return (0, momento.timestamp())
        fecha = interpretar_fecha(crudo) if isinstance(crudo, str) else None
        if fecha is not None:
            return (0, fecha.toordinal())
        numero = interpretar_numero(crudo) if isinstance(crudo, (int, float, str)) else None
        if numero is not None:
            return (0, float(numero))
        return (1, str(crudo or ""))

    grupos: dict[tuple, list[int]] = {}
    orden: list[tuple] = []
    for indice, fila in enumerate(filas):
        clave = _clave_grupo(fila, columnas_grupo)
        if clave not in grupos:
            grupos[clave] = []
            orden.append(clave)
        grupos[clave].append(indice)
    filas_salida = []
    bruscos = 0
    for clave in orden:
        anterior: float | None = None
        for indice in sorted(grupos[clave], key=lambda i: clave_tiempo(filas[i])):
            fila = filas[indice]
            salida = dict(fila)
            valor = valor_de.get(indice)
            if valor is None or anterior is None:
                salida["variación"] = None
                salida["variación (%)"] = None
                salida["cambio brusco"] = "no"
            else:
                variacion = valor - anterior
                porcentaje = 100 * variacion / anterior if anterior else None
                es_brusco = (
                    abs(porcentaje) >= umbral
                    if porcentaje is not None
                    else valor != 0
                )
                salida["variación"] = _normalizar(variacion)
                salida["variación (%)"] = (
                    _normalizar(porcentaje) if porcentaje is not None else None
                )
                salida["cambio brusco"] = "sí" if es_brusco else "no"
                bruscos += 1 if es_brusco else 0
            if valor is not None:
                anterior = valor
            filas_salida.append(salida)
    columnas = list(tabla.columnas) + [
        Columna("variación", "numero"),
        Columna("variación (%)", "numero"),
        Columna("cambio brusco", "texto"),
    ]
    resultado = _resultado_base(
        "tabla", f"{bruscos} cambio(s) brusco(s) de {len(tabla.filas)} filas"
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(pares)
    resultado["ausentes"] = ausentes
    avisos = [
        f"Cambio brusco: la variación de «{columna_valor.nombre}» contra "
        f"la fila anterior de su grupo alcanza el "
        f"{formatear_numero_es(_normalizar(umbral))} %, suba o baje. "
        "La primera fila de cada grupo no tiene anterior y no se inventa."
    ]
    if ausentes:
        avisos.append(
            f"{ausentes} fila(s) sin valor en «{columna_valor.nombre}» "
            "salen sin variación; la siguiente se compara con la última "
            "que sí tenía valor."
        )
    resultado["avisos"] = avisos
    return resultado


# --- Comparar, segmentar y texto y fechas: piezas que nacen -----------
# Segmentar por valor y por comportamiento y extraer patrones calculan
# en vivo en el banco, como «Segmentar filas parecidas», y enseñan su
# código R generado. Ninguna pone nombres de negocio automáticos ni
# inventa el dato que falta: lo vacío queda vacío y contado.


def _nombre_libre_banco(nombre: str, usados: set[str]) -> str:
    if nombre not in usados:
        return nombre
    contador = 2
    while f"{nombre} {contador}" in usados:
        contador += 1
    return f"{nombre} {contador}"


def _ejecutar_segmentar_por_valor(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Segmentos por valor: partes iguales (cuantiles) o cortes escritos."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_valor = _columna_o_error(
        tabla, str(parametros.get("columna_valor") or ""), pieza
    )
    metodo = str(parametros.get("metodo") or "cuantiles")
    if metodo not in ("cuantiles", "cortes"):
        raise ErrorPiezaBanco(
            "Di cómo partir en segmentos: en partes iguales según tus "
            "datos o por cortes que escribes."
        )
    filas = tabla.filas
    valor_de, ausentes = _valores_por_indice(filas, columna_valor)
    if not valor_de:
        raise ErrorPiezaBanco(
            f"«{columna_valor.nombre}» no trae ningún valor para segmentar."
        )
    if metodo == "cuantiles":
        numero = int(_numero_param(pieza, "numero_segmentos", 3))
        if numero < 2 or numero > 10:
            raise ErrorPiezaBanco("El número de segmentos va de 2 a 10.")
        valores = list(valor_de.values())
        cortes = [
            _cuantil_tipo7(valores, parte / numero)
            for parte in range(1, numero)
        ]
    else:
        crudo = str(parametros.get("cortes") or "").strip()
        trozos = [
            trozo.strip()
            for trozo in re.split(r"[;]", crudo)
            for trozo in trozo.split(",")
            if trozo.strip()
        ] if crudo else []
        cortes = []
        for trozo in trozos:
            numero_corte = interpretar_numero(trozo)
            if numero_corte is None:
                raise ErrorPiezaBanco(
                    f"El corte «{trozo}» no es un número: escribe los "
                    "cortes separados por comas, por ejemplo «100, 500»."
                )
            cortes.append(float(numero_corte))
        if not cortes:
            raise ErrorPiezaBanco(
                "Escribe al menos un corte, por ejemplo «100, 500», o "
                "parte en partes iguales según tus datos."
            )
        cortes = sorted(set(cortes))
    total_segmentos = len(cortes) + 1
    if total_segmentos == 2:
        nombres = ["valor bajo", "valor alto"]
    elif total_segmentos == 3:
        nombres = ["valor bajo", "valor medio", "valor alto"]
    else:
        nombres = [f"segmento {i}" for i in range(1, total_segmentos + 1)]
    nombre_segmento = _nombre_libre_banco(
        "segmento", {columna.nombre for columna in tabla.columnas}
    )
    conteos = [0] * total_segmentos
    sumas = [0.0] * total_segmentos
    filas_salida = []
    for indice, fila in enumerate(filas):
        salida = dict(fila)
        valor = valor_de.get(indice)
        if valor is None:
            salida[nombre_segmento] = None
        else:
            segmento = sum(1 for corte in cortes if valor > corte)
            salida[nombre_segmento] = nombres[segmento]
            conteos[segmento] += 1
            sumas[segmento] += valor
        filas_salida.append(salida)
    total = sum(sumas)
    columnas = list(tabla.columnas) + [Columna(nombre_segmento, "texto")]
    resultado = _resultado_base(
        "tabla",
        f"{len(valor_de)} filas en {total_segmentos} segmentos por "
        f"«{columna_valor.nombre}»",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    cifra: dict[str, Any] = {
        "filas_usadas": len(valor_de),
        "segmentos": total_segmentos,
        "suma_total": _normalizar(total),
    }
    for i, corte in enumerate(cortes, start=1):
        cifra[f"corte_{i}"] = _normalizar(corte)
    resultado["cifra"] = cifra
    resultado["filas_entrada"] = len(filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(valor_de)
    resultado["ausentes"] = ausentes
    detalle = "; ".join(
        f"{nombres[i]}: {conteos[i]} "
        f"{'fila' if conteos[i] == 1 else 'filas'}, suma "
        f"{formatear_numero_es(_normalizar(sumas[i]))}"
        + (
            f" ({formatear_numero_es(_normalizar(100 * sumas[i] / total))} % del total)"
            if total
            else ""
        )
        for i in range(total_segmentos)
    )
    avisos = [
        (
            "Segmentos en partes iguales según tus datos, con cortes en "
            if metodo == "cuantiles"
            else "Segmentos por tus cortes en "
        )
        + ", ".join(formatear_numero_es(_normalizar(corte)) for corte in cortes)
        + f" de «{columna_valor.nombre}». {detalle}."
    ]
    if ausentes:
        avisos.append(
            f"{ausentes} fila(s) sin valor en «{columna_valor.nombre}» "
            "quedan sin segmento, contadas; no se les ha inventado ninguno."
        )
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        "Un valor justo en un corte queda en el segmento de abajo. "
        "Los segmentos se nombran por su valor, no por lo que convenga "
        "hacer con ellos: eso lo decides tú."
    ]
    return resultado


def _ejecutar_segmentar_por_comportamiento(
    pieza: PiezaBanco, entradas: list[dict]
) -> dict:
    """Crece, se mantiene o cae: primera mitad contra segunda, por grupo."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_fecha = _columna_o_error(
        tabla, str(parametros.get("columna_fecha") or ""), pieza
    )
    columna_valor = _columna_o_error(
        tabla, str(parametros.get("columna_valor") or ""), pieza
    )
    columnas_grupo = [
        _columna_o_error(tabla, nombre, pieza)
        for nombre in _columnas_param(pieza, "columnas_grupo")
    ]
    umbral = _numero_param(pieza, "umbral", 20)
    if umbral < 0:
        raise ErrorPiezaBanco("El umbral no puede ser negativo.")
    filas = tabla.filas
    valor_de, ausentes = _valores_por_indice(filas, columna_valor)

    def clave_tiempo(fila: dict) -> tuple:
        crudo = fila.get(columna_fecha.nombre)
        momento = interpretar_momento(crudo) if isinstance(crudo, str) else None
        if momento is not None:
            return (0, momento.timestamp())
        fecha = interpretar_fecha(crudo) if isinstance(crudo, str) else None
        if fecha is not None:
            return (0, float(fecha.toordinal()))
        numero = (
            interpretar_numero(crudo)
            if isinstance(crudo, (int, float, str))
            else None
        )
        if numero is not None:
            return (0, float(numero))
        return (1, str(crudo or ""))

    grupos: dict[tuple, list[int]] = {}
    orden: list[tuple] = []
    etiquetas: dict[tuple, dict[str, str]] = {}
    for indice, fila in enumerate(filas):
        clave = _clave_grupo(fila, columnas_grupo)
        if clave not in grupos:
            grupos[clave] = []
            orden.append(clave)
            etiquetas[clave] = {
                columna.nombre: etiqueta_grupo(fila.get(columna.nombre))
                for columna in columnas_grupo
            }
        grupos[clave].append(indice)
    filas_salida = []
    conteos = {"crece": 0, "se mantiene": 0, "cae": 0, "sin datos suficientes": 0}
    for clave in orden:
        indices = [
            indice
            for indice in sorted(
                grupos[clave], key=lambda i: clave_tiempo(filas[i])
            )
            if indice in valor_de
        ]
        salida = dict(etiquetas[clave])
        salida["filas"] = len(indices)
        if len(indices) < 2:
            salida["media primera mitad"] = (
                _normalizar(valor_de[indices[0]]) if indices else None
            )
            salida["media segunda mitad"] = None
            salida["variación (%)"] = None
            salida["segmento"] = "sin datos suficientes"
        else:
            mitad = len(indices) // 2
            primera = [valor_de[i] for i in indices[:mitad]]
            segunda = [valor_de[i] for i in indices[mitad:]]
            media_primera = sum(primera) / len(primera)
            media_segunda = sum(segunda) / len(segunda)
            variacion = (
                100 * (media_segunda - media_primera) / abs(media_primera)
                if media_primera
                else None
            )
            if variacion is None:
                segmento = (
                    "crece"
                    if media_segunda > 0
                    else "cae"
                    if media_segunda < 0
                    else "se mantiene"
                )
            elif variacion >= umbral:
                segmento = "crece"
            elif variacion <= -umbral:
                segmento = "cae"
            else:
                segmento = "se mantiene"
            salida["media primera mitad"] = _normalizar(media_primera)
            salida["media segunda mitad"] = _normalizar(media_segunda)
            salida["variación (%)"] = (
                _normalizar(variacion) if variacion is not None else None
            )
            salida["segmento"] = segmento
        conteos[salida["segmento"]] += 1
        filas_salida.append(salida)
    columnas = [Columna(c.nombre, "texto") for c in columnas_grupo] + [
        Columna("filas", "entero"),
        Columna("media primera mitad", "numero"),
        Columna("media segunda mitad", "numero"),
        Columna("variación (%)", "numero"),
        Columna("segmento", "texto"),
    ]
    resultado = _resultado_base(
        "tabla",
        f"{len(filas_salida)} grupo(s): {conteos['crece']} crece, "
        f"{conteos['se mantiene']} se mantiene, {conteos['cae']} cae",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    resultado["cifra"] = {
        "grupos": len(filas_salida),
        "crece": conteos["crece"],
        "se_mantiene": conteos["se mantiene"],
        "cae": conteos["cae"],
        "sin_datos_suficientes": conteos["sin datos suficientes"],
        "filas_usadas": len(valor_de),
    }
    resultado["filas_entrada"] = len(filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(valor_de)
    resultado["ausentes"] = ausentes
    avisos = [
        f"Comportamiento de «{columna_valor.nombre}» ordenado por "
        f"«{columna_fecha.nombre}»: media de la primera mitad de filas "
        f"de cada grupo contra la de la segunda. Crece o cae si la "
        f"variación alcanza el {formatear_numero_es(_normalizar(umbral))} %; "
        "entre medias, se mantiene."
    ]
    if conteos["sin datos suficientes"]:
        avisos.append(
            f"{conteos['sin datos suficientes']} grupo(s) con menos de 2 "
            "filas con valor quedan «sin datos suficientes»: no se les "
            "inventa una variación."
        )
    if ausentes:
        avisos.append(
            f"{ausentes} fila(s) sin valor en «{columna_valor.nombre}» "
            "no entran en ninguna mitad, contadas."
        )
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        "Con un número impar de filas, la fila del medio cuenta en la "
        "segunda mitad. Es una foto de dos mitades, no una previsión."
    ]
    return resultado


_PATRONES_TEXTO = {
    "correo": (
        r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
        "correo extraído",
    ),
    "telefono": (
        r"(?:\+34[\s.\-]?)?[6789]\d{2}[\s.\-]?\d{3}[\s.\-]?\d{3}",
        "teléfono extraído",
    ),
    "codigo_postal": (r"\b\d{5}\b", "código postal extraído"),
    "importe": (
        r"\d{1,3}(?:\.\d{3})+(?:,\d{2})?\s?€|\d+(?:,\d{2})?\s?€",
        "importe extraído",
    ),
    "fecha": (r"\b\d{1,2}/\d{1,2}/\d{4}\b", "fecha extraída"),
    "referencia": (
        r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}(?:[-/][A-Za-z0-9]+)+\b"
        r"|\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+\d{3,}\b",
        "referencia extraída",
    ),
}


def _ejecutar_extraer_patrones(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Extrae el patrón que lleve dentro cada texto, sin tocar el original."""
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_texto = _columna_o_error(
        tabla, str(parametros.get("columna_texto") or ""), pieza
    )
    patron = str(parametros.get("patron") or "correo")
    if patron == "propio":
        crudo = str(parametros.get("patron_propio") or "").strip()
        if not crudo:
            raise ErrorPiezaBanco(
                "Escribe tu patrón, por ejemplo «[A-Z]{3}-\\d{4}», o "
                "elige uno de los patrones ya hechos."
            )
        nombre_defecto = "patrón extraído"
        try:
            expresion = re.compile(crudo)
        except re.error as error:
            raise ErrorPiezaBanco(
                f"Tu patrón «{crudo}» no vale como expresión regular "
                f"({error.msg}). Revísalo y vuelve a probar; no se ha "
                "extraído nada a medias."
            ) from None
    elif patron in _PATRONES_TEXTO:
        crudo, nombre_defecto = _PATRONES_TEXTO[patron]
        expresion = re.compile(crudo)
    else:
        raise ErrorPiezaBanco(
            "Elige qué patrón extraer: correo, teléfono, código postal, "
            "importe, fecha, referencia o uno tuyo."
        )
    nombre_columna = str(parametros.get("nombre_columna") or "").strip()
    nombre_extraido = _nombre_libre_banco(
        nombre_columna or nombre_defecto,
        {columna.nombre for columna in tabla.columnas},
    )
    nombre_cuenta = _nombre_libre_banco(
        "nº de coincidencias",
        {columna.nombre for columna in tabla.columnas} | {nombre_extraido},
    )
    filas_salida = []
    con_patron = 0
    coincidencias_total = 0
    sin_texto = 0
    for fila in tabla.filas:
        salida = dict(fila)
        crudo_texto = fila.get(columna_texto.nombre)
        if es_vacio(crudo_texto):
            sin_texto += 1
            salida[nombre_extraido] = None
            salida[nombre_cuenta] = 0
        else:
            encontradas = expresion.findall(str(crudo_texto))
            # Con grupos en el patrón, findall devuelve tuplas: manda
            # la coincidencia entera, no un trozo.
            if encontradas and isinstance(encontradas[0], tuple):
                encontradas = [
                    coincidencia.group(0)
                    for coincidencia in expresion.finditer(str(crudo_texto))
                ]
            salida[nombre_extraido] = encontradas[0] if encontradas else None
            salida[nombre_cuenta] = len(encontradas)
            if encontradas:
                con_patron += 1
                coincidencias_total += len(encontradas)
        filas_salida.append(salida)
    columnas = list(tabla.columnas) + [
        Columna(nombre_extraido, "texto"),
        Columna(nombre_cuenta, "entero"),
    ]
    resultado = _resultado_base(
        "tabla",
        f"{con_patron} de {len(tabla.filas)} textos con patrón, "
        f"{coincidencias_total} "
        f"{'coincidencia' if coincidencias_total == 1 else 'coincidencias'} "
        "en total",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(tuple(columnas), filas_salida))
    resultado["cifra"] = {
        "filas_con_patron": con_patron,
        "coincidencias_total": coincidencias_total,
        "filas_usadas": len(tabla.filas) - sin_texto,
    }
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = len(tabla.filas) - sin_texto
    resultado["ausentes"] = sin_texto
    avisos = [
        f"Se extrae la primera coincidencia de cada texto de "
        f"«{columna_texto.nombre}» y se cuenta cuántas hay: "
        f"{con_patron} de {len(tabla.filas)} textos traen patrón y "
        f"suman {coincidencias_total} "
        f"{'coincidencia' if coincidencias_total == 1 else 'coincidencias'}. "
        "El texto original "
        "no se toca."
    ]
    sin_patron = len(tabla.filas) - sin_texto - con_patron
    if sin_patron:
        avisos.append(
            f"{sin_patron} texto(s) sin ninguna coincidencia quedan con "
            "la celda vacía, contados; no se les ha inventado nada."
        )
    if sin_texto:
        avisos.append(
            f"{sin_texto} fila(s) sin texto en «{columna_texto.nombre}», contadas."
        )
    resultado["avisos"] = avisos
    return resultado
