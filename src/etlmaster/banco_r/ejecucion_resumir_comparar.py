"""Ejecución de agrupar, comparar y resumir en el banco R."""

import math
import statistics
from typing import Any

from etlmaster.dominio.piezas_trasladadas import origen_de
from etlmaster.dashboard.informes import NOMBRES_MEDIDA, calcular_informe
from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    clave_canonica,
    error_valores_que_no_encajan,
    es_vacio,
    etiqueta_canonica,
    etiqueta_grupo,
)

from .ejecucion_entrada import (
    _clave_orden_grupo,
    _columna_o_error,
    _entrada_tabla,
    _numero_de,
    _numeros_de,
    _resultado_base,
    _tipo_numerico,
)
from .grafo import (
    ErrorPiezaBanco,
    _normalizar,
    _suma_segura,
    _tabla_a_dict,
    campo_base_agrupar,
    campo_medida_agrupar,
    campos_agrupar,
    formatear_numero_es,
    formatear_p,
    medida_agrupar,
    semilla_de,
)


def _ejecutar_agrupar(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Agrupa y calcula una medida, como el antiguo informe de debajo.

    Mismo cálculo que un informe guardado (``calcular_informe``):
    contar filas, sumar, media, mínimo, máximo, distintos, primero,
    último, mediana, percentiles, media ponderada y porcentajes,
    agrupando por uno o más campos. La tabla que pasa aquí lleva
    solo las columnas de agrupación y la medida (canal e importe al
    sumar), sin columna «filas» ni cuentas de la agrupación añadidas:
    al contar, el conteo sí es el resultado y esa es su columna. Las
    cuentas de la pieza (usadas/ausentes) van en el resultado, fuera
    de la tabla, y reconcilian: entraron = usadas + ausentes.
    """
    origen = origen_de(pieza.parametros)
    if origen is not None and origen.get("banco") == "trabajo":
        # Definición migrada desde Trabajo: se honra su semántica (un
        # grupo por cada fila sin clave, sus nombres de columna y su
        # redondeo) delegando en el cálculo de siempre.
        from etlmaster.trabajo.nodos import ejecutar_accion

        tabla_origen = _entrada_tabla(entradas, pieza)
        parametros_origen = {
            "agrupar": list(pieza.parametros.get("agrupar_campos") or []),
            "medidas": pieza.parametros.get("medidas") or [],
        }
        try:
            resultado_accion = ejecutar_accion(
                "agrupar_resumir", parametros_origen, [tabla_origen]
            )
        except ValueError as error:
            raise ErrorPiezaBanco(str(error)) from None
        resultado = _resultado_base(
            "tabla",
            f"{len(resultado_accion.tabla.filas)} grupos por "
            + ", ".join(parametros_origen["agrupar"]),
        )
        resultado["tabla"] = _tabla_a_dict(resultado_accion.tabla)
        resultado["filas_entrada"] = len(tabla_origen.filas)
        resultado["filas_salida"] = len(resultado_accion.tabla.filas)
        resultado["filas_usadas"] = len(tabla_origen.filas)
        resultado["avisos"] = list(resultado_accion.avisos)
        return resultado
    tabla = _entrada_tabla(entradas, pieza)
    campos = campos_agrupar(pieza)
    for campo in campos:
        _columna_o_error(tabla, campo, pieza)
    medida = medida_agrupar(pieza)
    campo_medida = campo_medida_agrupar(pieza)
    campo_base = campo_base_agrupar(pieza)
    if medida != "contar":
        _columna_o_error(tabla, campo_medida or "", pieza)
    if medida in ("porcentaje", "media_ponderada"):
        _columna_o_error(tabla, campo_base or "", pieza)
    try:
        tabla_resultado, avisos_calculo, total = calcular_informe(
            tabla,
            tuple(campos),
            medida,
            None if medida == "contar" else campo_medida,
            campo_base if medida in ("porcentaje", "media_ponderada") else None,
        )
    except ValueError as error:
        raise ErrorPiezaBanco(str(error)) from None

    def usada(fila: dict) -> bool:
        if medida == "contar":
            return True
        if campo_medida is None or es_vacio(fila.get(campo_medida)):
            return False
        if medida in ("porcentaje", "media_ponderada"):
            return campo_base is not None and not es_vacio(fila.get(campo_base))
        return True

    usadas = sum(1 for fila in tabla.filas if usada(fila))
    ausentes = len(tabla.filas) - usadas
    nombres = [columna.nombre for columna in tabla_resultado.columnas]
    # Solo agrupación y medida, tal cual calcular_informe: ninguna
    # columna «filas» de cuentas del grupo. Al contar, la columna de
    # la medida ya es «filas» con el conteo de cada grupo, que es el
    # resultado pedido y se queda.
    filas_salida = [dict(fila) for fila in tabla_resultado.filas]
    columnas = tabla_resultado.columnas
    nombre_medida = nombres[-1] if nombres else medida
    resumen = (
        f"{NOMBRES_MEDIDA.get(medida, medida).lower()} por " + ", ".join(campos)
        if medida == "contar"
        else f"{nombre_medida} por " + ", ".join(campos)
    )
    resultado = _resultado_base("tabla", resumen)
    resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas_salida))
    valores = [
        fila.get(nombre_medida)
        for fila in filas_salida
        if isinstance(fila.get(nombre_medida), int | float)
        and not isinstance(fila.get(nombre_medida), bool)
    ]
    resultado["cifra"] = {
        "resultado": _normalizar(valores[0]) if len(valores) == 1 else None,
        "total_general": total,
        "suma_resultados": (
            _suma_segura(valores) if valores and medida in ("contar", "sumar") else None
        ),
        "grupos": len(filas_salida),
        "filas_usadas": usadas,
    }
    avisos = list(avisos_calculo)
    if ausentes:
        que_falta = (
            f"«{campo_medida}» o «{campo_base}» vacío"
            if medida in ("porcentaje", "media_ponderada")
            else f"«{campo_medida}» vacío"
        )
        avisos.append(
            f"Se han usado {usadas} de {len(tabla.filas)} filas: "
            f"{ausentes} {'tiene' if ausentes == 1 else 'tienen'} "
            f"{que_falta} y no {'entra' if ausentes == 1 else 'entran'} "
            "en el cálculo."
        )
    sin_valor = [
        campo for campo in campos if any(es_vacio(fila.get(campo)) for fila in tabla.filas)
    ]
    if sin_valor:
        avisos.append(
            "Hay filas sin valor en "
            + ", ".join(f"«{campo}»" for campo in sin_valor)
            + ": forman su propio grupo con ese hueco vacío, no se han tirado."
        )
    resultado["avisos"] = avisos
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_salida)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    return resultado


def _resumen_grupo(valores: list[float]) -> dict[str, Any]:
    return {
        "filas": len(valores),
        "media": _normalizar(statistics.fmean(valores)) if valores else None,
        "mediana": _normalizar(statistics.median(valores)) if valores else None,
        "desviacion": (_normalizar(statistics.stdev(valores)) if len(valores) > 1 else None),
    }


def _ejecutar_comparar(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_grupo = _columna_o_error(tabla, str(parametros.get("columna_grupo") or ""), pieza)
    columna_valor = _columna_o_error(tabla, str(parametros.get("columna_valor") or ""), pieza)
    pares, ausentes_valor = _numeros_de(tabla, columna_valor)
    por_grupo: dict[str, list[float]] = {}
    registro_grupos: dict = {}
    ausentes_grupo = 0
    for fila, numero in pares:
        if es_vacio(fila.get(columna_grupo.nombre)):
            ausentes_grupo += 1
            continue
        etiqueta = etiqueta_canonica(
            fila.get(columna_grupo.nombre), columna_grupo.tipo, registro_grupos
        )
        por_grupo.setdefault(etiqueta, []).append(numero)
    ausentes = ausentes_valor + ausentes_grupo
    grupo_a = str(parametros.get("grupo_a") or "").strip()
    grupo_b = str(parametros.get("grupo_b") or "").strip()

    def _resolver_grupo(nombre: str) -> str:
        # El grupo elegido con otra escritura («2026-02-05» frente a
        # la etiqueta «05/02/2026») es el mismo grupo según su tipo.
        if not nombre or nombre in por_grupo:
            return nombre
        clave = clave_canonica(nombre, columna_grupo.tipo)
        for etiqueta in por_grupo:
            if clave_canonica(etiqueta, columna_grupo.tipo) == clave:
                return etiqueta
        return nombre

    grupo_a, grupo_b = _resolver_grupo(grupo_a), _resolver_grupo(grupo_b)
    disponibles = sorted(por_grupo, key=lambda e: _clave_orden_grupo(e, columna_grupo.tipo))
    if not grupo_a and not grupo_b and len(disponibles) == 2:
        grupo_a, grupo_b = disponibles
    # Usadas son solo las de los dos grupos elegidos: contar todos
    # los grupos decía que la comparación usaba filas que ni miraba,
    # y las cuentas no cuadraban con las medias enseñadas.
    elegidos = {grupo_a, grupo_b}
    usadas = sum(len(por_grupo[g]) for g in elegidos if g in por_grupo)
    otros_grupos = sum(
        len(valores) for grupo, valores in por_grupo.items() if grupo not in elegidos
    )
    supuestos: list[str] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas en la comparación: "
        f"{usadas}; fuera por valor vacío: {ausentes} "
        f"({ausentes_valor} sin «{columna_valor.nombre}» y {ausentes_grupo} "
        f"sin grupo en «{columna_grupo.nombre}»)"
        + (
            f"; fuera por ser de otros grupos no elegidos: {otros_grupos}." if otros_grupos else "."
        ),
        "Esto compara estos dos grupos en estas filas: no prueba que el "
        "grupo cause la diferencia ni vale para otros periodos o tablas.",
    ]
    columnas = (
        Columna(columna_grupo.nombre, "texto"),
        Columna(f"media de {columna_valor.nombre}", "numero"),
        Columna(f"mediana de {columna_valor.nombre}", "numero"),
        Columna("desviación", "numero"),
        Columna("filas", "entero"),
    )

    def parcial(
        avisos: list[str], cifra: dict | None = None, sin_contraste_r: bool = False
    ) -> dict:
        filas = []
        for etiqueta in (grupo_a, grupo_b):
            if etiqueta in por_grupo:
                resumen = _resumen_grupo(por_grupo[etiqueta])
                filas.append(
                    {
                        columna_grupo.nombre: etiqueta,
                        f"media de {columna_valor.nombre}": resumen["media"],
                        f"mediana de {columna_valor.nombre}": resumen["mediana"],
                        "desviación": resumen["desviacion"],
                        "filas": resumen["filas"],
                    }
                )
        resultado = _resultado_base("cifra", f"comparar {grupo_a or '?'} y {grupo_b or '?'}")
        resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas))
        resultado["cifra"] = cifra
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = len(filas)
        resultado["filas_usadas"] = usadas
        # Cuentas reconciliadas: entran = usadas + ausentes, donde
        # ausentes son los vacíos y los de otros grupos no elegidos
        # (el desglose va en los supuestos).
        resultado["ausentes"] = ausentes + otros_grupos
        # Solo el fallo de R (ausente o roto) deja un resultado
        # descriptivo enviable al dashboard, marcado sin contraste.
        # Un freno de supuestos no lleva esta marca: no es un resultado.
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        return resultado

    if not grupo_a or not grupo_b or grupo_a == grupo_b:
        lista = ", ".join(f"«{grupo}»" for grupo in disponibles) or "ninguno con datos"
        raise ErrorPiezaBanco(
            "Elige los dos grupos que quieres comparar (con datos hay: "
            f"{lista}). Sin dos grupos no hay comparación que hacer.",
            datos=parcial([]),
        )
    for grupo in (grupo_a, grupo_b):
        if grupo not in por_grupo:
            lista = ", ".join(f"«{g}»" for g in disponibles) or "ninguno con datos"
            raise ErrorPiezaBanco(
                f"El grupo «{grupo}» no tiene filas con «{columna_valor.nombre}» "
                f"en la tabla que llega (grupos con datos: {lista}).",
                datos=parcial([]),
            )
    valores_a, valores_b = por_grupo[grupo_a], por_grupo[grupo_b]
    resumen_a, resumen_b = _resumen_grupo(valores_a), _resumen_grupo(valores_b)
    diferencia = _normalizar(float(resumen_b["media"]) - float(resumen_a["media"]))
    diferencia_porcentual = (
        _normalizar(100.0 * float(diferencia) / float(resumen_a["media"]))
        if resumen_a["media"]
        else None
    )
    # Tamaño del efecto descriptivo (también sin R): d de Cohen con
    # desviación combinada y g de Hedges con su corrección de muestra
    # pequeña. El contraste con R sigue siendo lo que da intervalo y p.
    n_a, n_b = len(valores_a), len(valores_b)
    efecto_d = None
    efecto_g = None
    if n_a > 1 and n_b > 1:
        varianza_combinada = (
            (n_a - 1) * float(resumen_a["desviacion"] or 0) ** 2
            + (n_b - 1) * float(resumen_b["desviacion"] or 0) ** 2
        ) / (n_a + n_b - 2)
        if varianza_combinada > 0:
            efecto_d = float(diferencia) / math.sqrt(varianza_combinada)
            correccion = 1 - 3 / (4 * (n_a + n_b) - 9) if (n_a + n_b) > 2 else 1.0
            efecto_g = efecto_d * correccion
    cifra_base = {
        "diferencia": diferencia,
        "diferencia_porcentual": diferencia_porcentual,
        "diferencia_medianas": _normalizar(
            float(resumen_b["mediana"]) - float(resumen_a["mediana"])
        ),
        "tamano_efecto_d": _normalizar(efecto_d) if efecto_d is not None else None,
        "tamano_efecto_g": _normalizar(efecto_g) if efecto_g is not None else None,
        f"media_{grupo_a}": resumen_a["media"],
        f"media_{grupo_b}": resumen_b["media"],
        f"filas_{grupo_a}": resumen_a["filas"],
        f"filas_{grupo_b}": resumen_b["filas"],
        "filas_usadas": usadas,
    }
    avisos: list[str] = []
    menor, mayor = sorted((len(valores_a), len(valores_b)))
    if menor and mayor >= 2 * menor:
        avisos.append(
            f"Revisa: grupos desiguales («{grupo_a}» tiene {len(valores_a)} "
            f"filas usadas y «{grupo_b}» {len(valores_b)}). La comparación "
            "sigue siendo válida con la prueba de Welch, pero el grupo "
            "pequeño manda en la precisión."
        )
    if menor < 10:
        avisos.append(
            f"Ojo: el grupo más pequeño solo tiene {menor} filas usadas. "
            "Con tan pocas, cualquier diferencia puede ser azar: no saques "
            "conclusiones firmes."
        )
    if diferencia_porcentual is None:
        avisos.append(
            f"La media de «{grupo_a}» es cero, así que la diferencia en "
            "porcentaje no se puede calcular; mira la diferencia absoluta."
        )
    supuestos.append(
        f"«{grupo_a}»: {resumen_a['filas']} filas, media "
        f"{formatear_numero_es(resumen_a['media'])}, mediana "
        f"{formatear_numero_es(resumen_a['mediana'])}. «{grupo_b}»: "
        f"{resumen_b['filas']} filas, media "
        f"{formatear_numero_es(resumen_b['media'])}, mediana "
        f"{formatear_numero_es(resumen_b['mediana'])}. Diferencia de medias "
        f"(«{grupo_b}» menos «{grupo_a}»): {formatear_numero_es(diferencia)}."
    )
    if efecto_d is not None:
        magnitud = abs(efecto_d)
        lectura = (
            "pequeña"
            if magnitud < 0.2
            else "entre pequeña y mediana"
            if magnitud < 0.5
            else "entre mediana y grande"
            if magnitud < 0.8
            else "grande"
        )
        supuestos.append(
            f"Tamaño del efecto: d = {formatear_numero_es(_normalizar(efecto_d))} "
            f"(g de Hedges = {formatear_numero_es(_normalizar(efecto_g))}), "
            f"una diferencia {lectura} comparada con la dispersión de los "
            "grupos. Es una regla orientativa: cuánto importa depende del "
            "tema y de la diferencia en unidades reales, no solo de d."
        )
    supuestos.append(
        "El contraste principal es Welch (no exige que los grupos se "
        "dispersen igual); Mann-Whitney acompaña sin suponer forma de "
        "campana y Shapiro-Wilk avisa si esa forma no encaja."
    )
    if menor < 2:
        raise ErrorPiezaBanco(
            "No se puede contrastar: un grupo tiene menos de 2 filas usadas "
            f"(«{grupo_a}»: {len(valores_a)}, «{grupo_b}»: {len(valores_b)}). "
            "Se enseñan las medias descriptivas, sin ninguna conclusión.",
            datos=parcial(avisos, cifra_base),
        )
    if (resumen_a["desviacion"] or 0) == 0 and (resumen_b["desviacion"] or 0) == 0:
        raise ErrorPiezaBanco(
            "No se puede contrastar: en los dos grupos todos los valores son "
            "iguales, así que no hay variación que comparar. Se enseñan las "
            "medias descriptivas, sin ninguna conclusión.",
            datos=parcial(avisos, cifra_base),
        )
    motor_r = contexto.get("motor_r")
    comparar_r = getattr(motor_r, "comparar_grupos", None)
    if comparar_r is None:
        raise ErrorPiezaBanco(
            "Sin contraste: falta R (R no encontrado en este equipo); "
            "las medias ya están y el resto funciona perfecto sin R. "
            "Descarga la última versión de R desde el enlace oficial de "
            "CRAN de este aviso, instálala y pulsa «Comprobar R».",
            datos=parcial(avisos, cifra_base, sin_contraste_r=True),
        )
    try:
        contraste = comparar_r(tabla, columna_grupo.nombre, columna_valor.nombre, grupo_a, grupo_b)
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan las medias y los supuestos ya comprobados; "
                "el resto del banco sigue igual."
            )
        raise ErrorPiezaBanco(
            mensaje, datos=parcial(avisos, cifra_base, sin_contraste_r=True)
        ) from None
    cifra = dict(cifra_base)
    for clave in (
        "intervalo_min",
        "intervalo_max",
        "p_valor",
        "p_valor_mann_whitney",
        "shapiro_a",
        "shapiro_b",
    ):
        if contraste.get(clave) is not None:
            cifra[clave] = _normalizar(float(contraste[clave]))
    if cifra.get("p_valor") is not None:
        supuestos.append(
            "El valor p ("
            + formatear_p(cifra["p_valor"])
            + ") dice cuánto encajaría una diferencia así si en realidad no "
            "hubiera diferencia entre grupos; no es un veredicto de «real» "
            "o «azar» y no mide cuánto importa la diferencia."
        )
    if cifra.get("intervalo_min") is not None and cifra.get("intervalo_max") is not None:
        supuestos.append(
            "Intervalo de confianza del 95 % para la diferencia de medias: "
            f"de {formatear_numero_es(cifra['intervalo_min'])} a "
            f"{formatear_numero_es(cifra['intervalo_max'])}. Si el intervalo "
            "incluye el cero, los datos también encajan con que no haya diferencia."
        )
    for grupo, clave in ((grupo_a, "shapiro_a"), (grupo_b, "shapiro_b")):
        valor_p = cifra.get(clave)
        if valor_p is not None and float(valor_p) < 0.05:
            avisos.append(
                f"La forma de «{grupo}» no parece de campana (Shapiro-Wilk "
                f"p = {formatear_p(valor_p)}): mira también las "
                "medianas y la prueba de Mann-Whitney antes de concluir."
            )
    resultado = parcial(avisos, cifra)
    resultado["resumen"] = (
        f"diferencia {formatear_numero_es(diferencia)} "
        f"({grupo_b} − {grupo_a}) · {usadas} filas usadas"
    )
    return resultado


def _cuantil_tipo7(valores: list[float], probabilidad: float) -> float:
    """Cuantil como el de R por defecto (tipo 7), para que coincida."""
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return ordenados[0]
    posicion = (len(ordenados) - 1) * probabilidad
    bajo = math.floor(posicion)
    alto = math.ceil(posicion)
    if bajo == alto:
        return ordenados[int(posicion)]
    return ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * (posicion - bajo)


# El elemento guardado «Resumen estadístico» del Dashboard se
# calcula con R de verdad (MotorR.resumen_columna, mismo núcleo
# que «Resumir una columna»): aquí no queda cálculo en Python
# duplicándolo ni funcionando sin R.


def _ejecutar_descriptivos(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Descriptivos de una columna numérica, en total o por grupo.

    Sin R también: media, mediana, dispersión, cuartiles, atípicos
    contados (nunca quitados) y asimetría, con ausentes reconciliados
    por grupo. Describe estas filas; no prueba causas.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_valor = _columna_o_error(tabla, str(parametros.get("columna_valor") or ""), pieza)
    nombre_grupo = str(parametros.get("columna_grupo") or "").strip()
    columna_grupo = _columna_o_error(tabla, nombre_grupo, pieza) if nombre_grupo else None
    # Valores malos bloquean sin cifra, como en el resto del banco.
    _numeros_de(tabla, columna_valor)
    por_grupo: dict[str, list[float]] = {}
    ausentes_por_grupo: dict[str, int] = {}
    ausentes = 0
    etiqueta_de_clave: dict[Any, str] = {}
    for fila in tabla.filas:
        if columna_grupo:
            crudo_grupo = fila.get(columna_grupo.nombre)
            # Grupo por clave canónica: «05/02/2026» y «2026-02-05»
            # son el mismo grupo, no dos.
            clave_grupo = clave_canonica(crudo_grupo, columna_grupo.tipo) or ("vacio", None)
            etiqueta = etiqueta_de_clave.setdefault(clave_grupo, etiqueta_grupo(crudo_grupo))
        else:
            etiqueta = "todas las filas"
        valor = fila.get(columna_valor.nombre)
        if es_vacio(valor):
            ausentes += 1
            ausentes_por_grupo[etiqueta] = ausentes_por_grupo.get(etiqueta, 0) + 1
            por_grupo.setdefault(etiqueta, [])
            continue
        por_grupo.setdefault(etiqueta, []).append(_numero_de(valor, columna_valor))
    usadas = sum(len(valores) for valores in por_grupo.values())
    if not usadas:
        raise ErrorPiezaBanco(
            f"«{columna_valor.nombre}» no tiene ningún valor numérico en la "
            "tabla que llega, así que no hay resumen que calcular. "
            "Revisa la pieza anterior o elige otra columna."
        )
    etiquetas = sorted(
        por_grupo,
        key=lambda e: _clave_orden_grupo(e, columna_grupo.tipo if columna_grupo else ""),
    )
    filas: list[dict] = []
    avisos: list[str] = []
    for etiqueta in etiquetas:
        valores = por_grupo[etiqueta]
        if not valores:
            filas.append(
                {
                    "grupo": etiqueta,
                    "filas usadas": 0,
                    "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                    "media": None,
                    "mediana": None,
                    "desviación": None,
                    "mínimo": None,
                    "cuartil 1": None,
                    "cuartil 3": None,
                    "máximo": None,
                    "rango intercuartílico": None,
                    "atípicos": 0,
                    "asimetría": None,
                }
            )
            avisos.append(
                f"El grupo «{etiqueta}» no tiene valores de "
                f"«{columna_valor.nombre}»: sale en la tabla con sus "
                "ausentes contados y sin cifras inventadas."
            )
            continue
        media = statistics.fmean(valores)
        desviacion = statistics.stdev(valores) if len(valores) > 1 else None
        q1 = _cuantil_tipo7(valores, 0.25)
        q3 = _cuantil_tipo7(valores, 0.75)
        rango_iqr = q3 - q1
        atipicos = sum(1 for v in valores if v < q1 - 1.5 * rango_iqr or v > q3 + 1.5 * rango_iqr)
        asimetria = None
        if len(valores) >= 3 and desviacion:
            momento = math.fsum((v - media) ** 3 for v in valores) / len(valores)
            asimetria = momento / (statistics.pstdev(valores) ** 3)
        filas.append(
            {
                "grupo": etiqueta,
                "filas usadas": len(valores),
                "ausentes": ausentes_por_grupo.get(etiqueta, 0),
                "media": _normalizar(media),
                "mediana": _normalizar(statistics.median(valores)),
                "desviación": _normalizar(desviacion) if desviacion is not None else None,
                "mínimo": _normalizar(min(valores)),
                "cuartil 1": _normalizar(q1),
                "cuartil 3": _normalizar(q3),
                "máximo": _normalizar(max(valores)),
                "rango intercuartílico": _normalizar(rango_iqr),
                "atípicos": atipicos,
                "asimetría": _normalizar(asimetria) if asimetria is not None else None,
            }
        )
        if atipicos:
            avisos.append(
                f"En «{etiqueta}» hay {atipicos} "
                f"{'valor atípico' if atipicos == 1 else 'valores atípicos'} "
                "(fuera de 1,5 veces el rango intercuartílico): se cuentan, "
                "no se quitan; la media los nota más que la mediana."
            )
        if asimetria is not None and abs(asimetria) > 1:
            avisos.append(
                f"«{etiqueta}» está muy torcido hacia "
                f"{'los valores altos' if asimetria > 0 else 'los valores bajos'} "
                f"(asimetría {formatear_numero_es(_normalizar(asimetria))}): "
                "la mediana describe mejor el centro que la media."
            )
        if len(valores) < 10:
            avisos.append(
                f"Ojo: «{etiqueta}» solo tiene {len(valores)} "
                f"{'fila usada' if len(valores) == 1 else 'filas usadas'}; "
                "su resumen describe esas filas y poco más."
            )
    if ausentes:
        avisos.insert(
            0,
            f"Se han usado {usadas} de {len(tabla.filas)} filas: {ausentes} "
            f"{'tiene' if ausentes == 1 else 'tienen'} «{columna_valor.nombre}» "
            "vacío y "
            f"{'queda fuera, contada' if ausentes == 1 else 'quedan fuera, contadas'} "
            "en la columna «ausentes» de su grupo.",
        )
    columnas = (
        Columna("grupo", "texto"),
        Columna("filas usadas", "entero"),
        Columna("ausentes", "entero"),
        Columna("media", "numero"),
        Columna("mediana", "numero"),
        Columna("desviación", "numero"),
        Columna("mínimo", "numero"),
        Columna("cuartil 1", "numero"),
        Columna("cuartil 3", "numero"),
        Columna("máximo", "numero"),
        Columna("rango intercuartílico", "numero"),
        Columna("atípicos", "entero"),
        Columna("asimetría", "numero"),
    )
    resultado = _resultado_base(
        "tabla",
        f"resumen de {columna_valor.nombre}"
        + (f" por {columna_grupo.nombre}" if columna_grupo else "")
        + f" · {usadas} filas usadas",
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas))
    primera = filas[0] if len(filas) == 1 else {}
    resultado["cifra"] = {
        "media": primera.get("media"),
        "mediana": primera.get("mediana"),
        "desviacion": primera.get("desviación"),
        "grupos": len(filas),
        "filas_usadas": usadas,
    }
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas: {usadas}; fuera "
        f"por «{columna_valor.nombre}» vacío: {ausentes}.",
        "Esto describe estas filas: no prueba causas ni vale para otros "
        "periodos. La media se mueve con los extremos; la mediana, menos.",
    ]
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    return resultado


def _ejecutar_frecuencias(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Frecuencias y proporciones de una columna, sin R también.

    El porcentaje principal reparte solo las filas con valor (el
    denominador se dice); el porcentaje del total incluye los
    ausentes, que salen como fila «sin valor» contada, nunca tirada.
    """
    tabla = _entrada_tabla(entradas, pieza)
    columna = _columna_o_error(tabla, str(pieza.parametros.get("columna") or ""), pieza)
    conteos: dict[str, int] = {}
    etiqueta_de_clave: dict[Any, str] = {}
    ausentes = 0
    for fila in tabla.filas:
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            ausentes += 1
            continue
        # Mismo valor según el tipo, misma frecuencia: 1, «1.0» y
        # «01» en número; dos formatos de la misma fecha; el correo
        # con otra capitalización.
        clave = clave_canonica(valor, columna.tipo) or ("vacio", None)
        etiqueta = etiqueta_de_clave.setdefault(clave, etiqueta_grupo(valor))
        conteos[etiqueta] = conteos.get(etiqueta, 0) + 1
    usadas = sum(conteos.values())
    if not usadas:
        raise ErrorPiezaBanco(
            f"«{columna.nombre}» está vacía en todas las filas que llegan, "
            "así que no hay frecuencias que contar. Revisa la pieza "
            "anterior o elige otra columna."
        )
    ordenadas = sorted(
        conteos.items(), key=lambda par: (-par[1], _clave_orden_grupo(par[0], columna.tipo))
    )
    filas: list[dict] = []
    acumulado = 0.0
    for etiqueta, cuenta in ordenadas:
        porcentaje = 100.0 * cuenta / usadas
        acumulado += porcentaje
        filas.append(
            {
                columna.nombre: etiqueta,
                "filas": cuenta,
                "porcentaje": _normalizar(porcentaje),
                "porcentaje del total": _normalizar(100.0 * cuenta / len(tabla.filas)),
                "porcentaje acumulado": _normalizar(acumulado),
            }
        )
    if ausentes:
        filas.append(
            {
                columna.nombre: "sin valor",
                "filas": ausentes,
                "porcentaje": None,
                "porcentaje del total": _normalizar(100.0 * ausentes / len(tabla.filas)),
                "porcentaje acumulado": None,
            }
        )
    avisos: list[str] = []
    if ausentes:
        avisos.append(
            f"De {len(tabla.filas)} filas, {ausentes} "
            f"{'tiene' if ausentes == 1 else 'tienen'} "
            f"«{columna.nombre}» vacío: salen como «sin valor» y el "
            "«porcentaje» reparte solo las filas con valor; el "
            "«porcentaje del total» las incluye."
        )
    if len(conteos) > 20:
        avisos.append(
            f"Hay {len(conteos)} valores distintos: la tabla es larga y "
            "cada porcentaje es pequeño. Agrupar antes puede ayudar a leerla."
        )
    if len(conteos) == 1:
        avisos.append(
            f"«{columna.nombre}» solo tiene un valor con datos "
            f"(«{ordenadas[0][0]}»): no hay nada que repartir."
        )
    columnas = (
        Columna(columna.nombre, "texto"),
        Columna("filas", "entero"),
        Columna("porcentaje", "numero"),
        Columna("porcentaje del total", "numero"),
        Columna("porcentaje acumulado", "numero"),
    )
    resultado = _resultado_base(
        "tabla", f"frecuencias de {columna.nombre} · {len(conteos)} valores"
    )
    resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas))
    resultado["cifra"] = {
        "categorias": len(conteos),
        "filas_usadas": usadas,
        "porcentaje_mayor": filas[0]["porcentaje"] if filas else None,
    }
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        f"Filas que llegan: {len(tabla.filas)}; con valor: {usadas}; "
        f"sin valor: {ausentes}. «Porcentaje» reparte las {usadas} con "
        "valor; «porcentaje del total» reparte todas las que llegan.",
        "Esto cuenta estas filas: no prueba causas ni vale para otros periodos.",
    ]
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    return resultado


def _ejecutar_contingencia(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """Cruce de dos columnas: conteos, supuestos y contraste con R.

    La tabla de conteos, los esperados, el estadístico chi-cuadrado y
    la V de Cramér se calculan aquí (descriptivos, también sin R); el
    valor p lo da R (chi-cuadrado o Fisher, con p simulado y semilla
    visible cuando los esperados son pequeños). Sin R queda en espera
    en ámbar, enviable sin valor p inventado.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_filas = _columna_o_error(tabla, str(parametros.get("columna_filas") or ""), pieza)
    columna_columnas = _columna_o_error(tabla, str(parametros.get("columna_columnas") or ""), pieza)
    metodo = str(parametros.get("metodo") or "auto")
    semilla = semilla_de(pieza)
    conteos: dict[tuple[str, str], int] = {}
    registro_filas: dict = {}
    registro_columnas: dict = {}
    ausentes_filas = 0
    ausentes_columnas = 0
    ausentes_ambas = 0
    for fila in tabla.filas:
        valor_fila = fila.get(columna_filas.nombre)
        valor_columna = fila.get(columna_columnas.nombre)
        if es_vacio(valor_fila) and es_vacio(valor_columna):
            ausentes_ambas += 1
            continue
        if es_vacio(valor_fila):
            ausentes_filas += 1
            continue
        if es_vacio(valor_columna):
            ausentes_columnas += 1
            continue
        clave = (
            etiqueta_canonica(valor_fila, columna_filas.tipo, registro_filas),
            etiqueta_canonica(valor_columna, columna_columnas.tipo, registro_columnas),
        )
        conteos[clave] = conteos.get(clave, 0) + 1
    ausentes = ausentes_filas + ausentes_columnas + ausentes_ambas
    usadas = sum(conteos.values())
    categorias_fila = sorted(
        {clave[0] for clave in conteos},
        key=lambda e: _clave_orden_grupo(e, columna_filas.tipo),
    )
    categorias_columna = sorted(
        {clave[1] for clave in conteos},
        key=lambda e: _clave_orden_grupo(e, columna_columnas.tipo),
    )
    supuestos: list[str] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas en el cruce: "
        f"{usadas}; fuera por valor vacío: {ausentes} "
        f"({ausentes_filas} sin «{columna_filas.nombre}», "
        f"{ausentes_columnas} sin «{columna_columnas.nombre}» y "
        f"{ausentes_ambas} sin ninguna de las dos).",
        "Cada fila debe ser una observación independiente: si la misma "
        "persona o pedido sale repetido, el contraste exagera la certeza.",
        "Esto cruza estas filas: una asociación no prueba que una "
        "columna cause la otra ni vale para otros periodos.",
    ]

    def tabla_matriz() -> dict:
        nombres_usados = {columna_filas.nombre}
        nombres_columna: dict[str, str] = {}
        for categoria in categorias_columna:
            nombre = categoria
            while nombre in nombres_usados:
                nombre = f"{nombre} (columna)"
            nombres_usados.add(nombre)
            nombres_columna[categoria] = nombre
        nombre_total = "total"
        while nombre_total in nombres_usados:
            nombre_total = f"{nombre_total} (suma)"
        filas_matriz: list[dict] = []
        for categoria_fila in categorias_fila:
            fila_matriz: dict[str, Any] = {columna_filas.nombre: categoria_fila}
            total_fila = 0
            for categoria_columna in categorias_columna:
                cuenta = conteos.get((categoria_fila, categoria_columna), 0)
                fila_matriz[nombres_columna[categoria_columna]] = cuenta
                total_fila += cuenta
            fila_matriz[nombre_total] = total_fila
            filas_matriz.append(fila_matriz)
        fila_total: dict[str, Any] = {columna_filas.nombre: nombre_total}
        for categoria_columna in categorias_columna:
            fila_total[nombres_columna[categoria_columna]] = sum(
                conteos.get((cf, categoria_columna), 0) for cf in categorias_fila
            )
        fila_total[nombre_total] = usadas
        filas_matriz.append(fila_total)
        columnas_matriz = (
            (Columna(columna_filas.nombre, "texto"),)
            + tuple(Columna(nombres_columna[c], "entero") for c in categorias_columna)
            + (Columna(nombre_total, "entero"),)
        )
        return _tabla_a_dict(Tabla(columnas_matriz, filas_matriz))

    def parcial(avisos: list[str], cifra: dict | None, sin_contraste_r: bool = False) -> dict:
        resultado = _resultado_base(
            "tabla",
            f"cruce {columna_filas.nombre} × {columna_columnas.nombre} · {usadas} filas usadas",
        )
        resultado["tabla"] = tabla_matriz() if categorias_fila and categorias_columna else None
        resultado["cifra"] = cifra
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = len(categorias_fila) + 1 if categorias_fila else 0
        resultado["filas_usadas"] = usadas
        resultado["ausentes"] = ausentes
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        resultado["semilla"] = semilla
        return resultado

    if len(categorias_fila) < 2 or len(categorias_columna) < 2:
        raise ErrorPiezaBanco(
            "No hay cruce que contrastar: hacen falta al menos dos valores "
            f"con datos en cada columna (en «{columna_filas.nombre}» hay "
            f"{len(categorias_fila)} y en «{columna_columnas.nombre}» "
            f"{len(categorias_columna)}). Se enseñan los conteos, sin conclusión.",
            datos=parcial([], {"filas_usadas": usadas}),
        )
    totales_fila = {
        cf: sum(conteos.get((cf, cc), 0) for cc in categorias_columna) for cf in categorias_fila
    }
    totales_columna = {
        cc: sum(conteos.get((cf, cc), 0) for cf in categorias_fila) for cc in categorias_columna
    }
    esperados = {
        (cf, cc): totales_fila[cf] * totales_columna[cc] / usadas
        for cf in categorias_fila
        for cc in categorias_columna
    }
    esperado_minimo = min(esperados.values())
    celdas_pequenas = sum(1 for esperado in esperados.values() if esperado < 5)
    chi_cuadrado = math.fsum(
        (conteos.get(clave, 0) - esperado) ** 2 / esperado for clave, esperado in esperados.items()
    )
    grados = (len(categorias_fila) - 1) * (len(categorias_columna) - 1)
    cramer_v = math.sqrt(
        chi_cuadrado / (usadas * min(len(categorias_fila) - 1, len(categorias_columna) - 1))
    )
    es_2x2 = len(categorias_fila) == 2 and len(categorias_columna) == 2
    if metodo == "auto":
        metodo_efectivo = "fisher" if es_2x2 and esperado_minimo < 5 else "chi_cuadrado"
    else:
        metodo_efectivo = metodo
    simular = (metodo_efectivo == "chi_cuadrado" and esperado_minimo < 5) or (
        metodo_efectivo == "fisher" and not es_2x2
    )
    avisos: list[str] = []
    if celdas_pequenas:
        avisos.append(
            f"Revisa: {celdas_pequenas} de {len(esperados)} celdas esperarían "
            f"menos de 5 filas si no hubiera asociación (la menor, "
            f"{formatear_numero_es(_normalizar(esperado_minimo))}). Por eso "
            + (
                "se usa Fisher, que no depende de esa aproximación."
                if metodo_efectivo == "fisher" and not simular
                else f"el valor p se simula con semilla {semilla} "
                f"(misma semilla y mismos datos, mismo p)."
            )
        )
    if usadas < 20:
        avisos.append(
            f"Ojo: el cruce solo usa {usadas} filas; cualquier asociación "
            "puede ser azar: no saques conclusiones firmes."
        )
    supuestos.append(
        f"Esperado mínimo si no hubiera asociación: "
        f"{formatear_numero_es(_normalizar(esperado_minimo))}; celdas con "
        f"esperado menor que 5: {celdas_pequenas} de {len(esperados)}. "
        f"Chi-cuadrado (sin corrección de Yates): "
        f"{formatear_numero_es(_normalizar(chi_cuadrado))} con {grados} "
        f"{'grado' if grados == 1 else 'grados'} de libertad. "
        f"V de Cramér: {formatear_numero_es(_normalizar(cramer_v))} "
        "(0 = sin asociación en estas filas, 1 = asociación total; "
        "cuánto importa depende del tema, no solo del número)."
    )
    if simular:
        supuestos.append(
            f"El valor p se simula en R con semilla {semilla}: repetir con "
            "la misma semilla y los mismos datos da el mismo p."
        )
    cifra_base: dict[str, Any] = {
        "chi_cuadrado": _normalizar(chi_cuadrado),
        "grados_libertad": grados,
        "cramer_v": _normalizar(cramer_v),
        "esperado_minimo": _normalizar(esperado_minimo),
        "celdas_esperado_menor_5": celdas_pequenas,
        "filas_usadas": usadas,
        "semilla": semilla,
    }
    motor_r = contexto.get("motor_r")
    contingencia_r = getattr(motor_r, "contingencia", None)
    if contingencia_r is None:
        raise ErrorPiezaBanco(
            "Sin contraste: falta R (R no encontrado en este equipo); "
            "los conteos ya están y el resto funciona perfecto sin R. "
            "Descarga la última versión de R desde el enlace oficial de "
            "CRAN de este aviso, instálala y pulsa «Comprobar R».",
            datos=parcial(avisos, cifra_base, sin_contraste_r=True),
        )
    try:
        contraste = contingencia_r(
            tabla,
            columna_filas.nombre,
            columna_columnas.nombre,
            metodo_efectivo,
            simular,
            semilla,
        )
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan los conteos y los supuestos ya comprobados; "
                "el resto del banco sigue igual."
            )
        raise ErrorPiezaBanco(
            mensaje, datos=parcial(avisos, cifra_base, sin_contraste_r=True)
        ) from None
    cifra = dict(cifra_base)
    if contraste.get("p_valor") is not None:
        cifra["p_valor"] = _normalizar(float(contraste["p_valor"]))
        nombre_metodo = "Fisher" if metodo_efectivo == "fisher" else "chi-cuadrado"
        supuestos.append(
            f"Contraste {nombre_metodo}"
            + (" con p simulado" if simular else "")
            + f": valor p = {formatear_p(cifra['p_valor'])}. Dice "
            "cuánto encajaría un cruce así si en realidad no hubiera "
            "asociación; no es un veredicto de «real» o «azar» y no mide "
            "cuánto importa la asociación (para eso mira los conteos, los "
            "porcentajes y la V de Cramér)."
        )
    return parcial(avisos, cifra)


def _pares_dos_columnas(
    tabla: Tabla, columna_x: Columna, columna_y: Columna
) -> tuple[list[tuple[dict, float, float]], int, int, int]:
    """Pares completos de dos columnas numéricas, ausentes reconciliados.

    Un valor no vacío que no es número bloquea sin cifra, como en el
    resto del banco. Devuelve pares y ausentes solo-x, solo-y y ambas.
    """
    pares: list[tuple[dict, float, float]] = []
    ausentes_x = ausentes_y = ausentes_ambas = 0
    malos_x: list[Any] = []
    malos_y: list[Any] = []
    for fila in tabla.filas:
        valor_x, valor_y = fila.get(columna_x.nombre), fila.get(columna_y.nombre)
        numero_x = numero_y = None
        if not es_vacio(valor_x):
            try:
                numero_x = _numero_de(valor_x, columna_x)
            except ValueError:
                malos_x.append(valor_x)
        if not es_vacio(valor_y):
            try:
                numero_y = _numero_de(valor_y, columna_y)
            except ValueError:
                malos_y.append(valor_y)
        if es_vacio(valor_x) and es_vacio(valor_y):
            ausentes_ambas += 1
        elif es_vacio(valor_x):
            ausentes_x += 1
        elif es_vacio(valor_y):
            ausentes_y += 1
        elif numero_x is not None and numero_y is not None:
            pares.append((fila, numero_x, numero_y))
    if malos_x:
        raise ErrorPiezaBanco(
            str(error_valores_que_no_encajan(columna_x.nombre, malos_x, _tipo_numerico(columna_x)))
        )
    if malos_y:
        raise ErrorPiezaBanco(
            str(error_valores_que_no_encajan(columna_y.nombre, malos_y, _tipo_numerico(columna_y)))
        )
    return pares, ausentes_x, ausentes_y, ausentes_ambas


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    """Coeficiente de Pearson, o ``None`` si una columna es constante."""
    media_x, media_y = statistics.fmean(xs), statistics.fmean(ys)
    sxx = math.fsum((x - media_x) ** 2 for x in xs)
    syy = math.fsum((y - media_y) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return None
    return math.fsum(
        (x - media_x) * (y - media_y) for x, y in zip(xs, ys, strict=True)
    ) / math.sqrt(sxx * syy)


def _rangos(valores: list[float]) -> list[float]:
    """Rangos con empates promediados, como R (para Spearman)."""
    orden = sorted(range(len(valores)), key=lambda i: valores[i])
    rangos = [0.0] * len(valores)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and valores[orden[j + 1]] == valores[orden[i]]:
            j += 1
        rango_medio = (i + j) / 2 + 1
        for k in range(i, j + 1):
            rangos[orden[k]] = rango_medio
        i = j + 1
    return rangos


def _ols(diseno: list[list[float]], y: list[float]) -> list[float] | None:
    """Mínimos cuadrados por QR (Gram-Schmidt modificado).

    Devuelve los coeficientes, o ``None`` si el diseño es singular
    (una columna es combinación exacta de otras o constante): ahí no
    hay coeficientes únicos que enseñar y no se inventan.
    """
    n = len(y)
    k = len(diseno[0]) if diseno else 0
    columnas = [[diseno[i][j] for i in range(n)] for j in range(k)]
    q: list[list[float]] = []
    r = [[0.0] * k for _ in range(k)]
    for j in range(k):
        vector = list(columnas[j])
        norma_original = math.sqrt(math.fsum(v * v for v in vector))
        for i in range(j):
            r[i][j] = math.fsum(q[i][t] * vector[t] for t in range(n))
            vector = [vector[t] - r[i][j] * q[i][t] for t in range(n)]
        norma = math.sqrt(math.fsum(v * v for v in vector))
        if norma <= 1e-10 * max(norma_original, 1.0):
            return None
        r[j][j] = norma
        q.append([v / norma for v in vector])
    qty = [math.fsum(q[j][t] * y[t] for t in range(n)) for j in range(k)]
    coeficientes = [0.0] * k
    for j in range(k - 1, -1, -1):
        resto = qty[j] - math.fsum(r[j][m] * coeficientes[m] for m in range(j + 1, k))
        coeficientes[j] = resto / r[j][j]
    return coeficientes


def _ajustados(diseno: list[list[float]], coeficientes: list[float]) -> list[float]:
    return [
        math.fsum(fila[j] * coeficientes[j] for j in range(len(coeficientes))) for fila in diseno
    ]


def _espera_r(parcial: dict, mensaje: str) -> ErrorPiezaBanco:
    """Error de espera en ámbar: descriptivo hecho, contraste con R."""
    return ErrorPiezaBanco(mensaje, datos=parcial)
