"""Ejecución de relacionar y prever en el banco R."""

import math
import statistics
from typing import Any

from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import Columna, Tabla, es_vacio, etiqueta_grupo, interpretar_fecha

from .ejecucion_entrada import (
    _columna_o_error,
    _entrada_tabla,
    _numero_de,
    _numeros_de,
    _resultado_base,
)
from .ejecucion_resumir_comparar import (
    _ajustados,
    _espera_r,
    _ols,
    _pares_dos_columnas,
    _pearson,
    _rangos,
)
from .grafo import (
    ErrorPiezaBanco,
    _normalizar,
    _tabla_a_dict,
    columnas_predictoras,
    entero_param,
    formatear_numero_es,
    formatear_p,
    semilla_de,
)


def _ejecutar_correlacion(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """Correlación Pearson/Spearman con supuestos y n usado.

    El coeficiente se calcula en la pieza (descriptivo); el intervalo
    (Pearson) y el valor p los da R. Sin R queda en espera en ámbar,
    enviable sin intervalo ni p inventado.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_x = _columna_o_error(tabla, str(parametros.get("columna_x") or ""), pieza)
    columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
    metodo = str(parametros.get("metodo") or "ambos")
    pares, ausentes_x, ausentes_y, ausentes_ambas = _pares_dos_columnas(tabla, columna_x, columna_y)
    ausentes = ausentes_x + ausentes_y + ausentes_ambas
    xs = [par[1] for par in pares]
    ys = [par[2] for par in pares]
    n = len(pares)
    supuestos: list[str] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas (con las dos "
        f"columnas): {n}; fuera por valor vacío: {ausentes} "
        f"({ausentes_x} sin «{columna_x.nombre}», {ausentes_y} sin "
        f"«{columna_y.nombre}» y {ausentes_ambas} sin ninguna de las dos).",
        "Cada fila debe ser una observación independiente: si la misma "
        "persona o pedido sale repetido, el contraste exagera la certeza.",
        "Correlación no es causa: que dos columnas suban a la vez no "
        "prueba que una mueva a la otra; puede haber una tercera detrás.",
    ]
    contraste_r: dict[str, float] = {}

    def parcial(avisos: list[str], cifra: dict | None, sin_contraste_r: bool = False) -> dict:
        filas = []
        if metodo in ("ambos", "pearson") and cifra and cifra.get("pearson_r") is not None:
            filas.append(
                {
                    "método": "Pearson",
                    "coeficiente": cifra["pearson_r"],
                    "filas usadas": n,
                    "intervalo mínimo": (
                        _normalizar(contraste_r["pearson_intervalo_min"])
                        if "pearson_intervalo_min" in contraste_r
                        else None
                    ),
                    "intervalo máximo": (
                        _normalizar(contraste_r["pearson_intervalo_max"])
                        if "pearson_intervalo_max" in contraste_r
                        else None
                    ),
                    "valor p": (
                        _normalizar(contraste_r["pearson_p"])
                        if "pearson_p" in contraste_r
                        else None
                    ),
                }
            )
        if metodo in ("ambos", "spearman") and cifra and cifra.get("spearman_rho") is not None:
            filas.append(
                {
                    "método": "Spearman",
                    "coeficiente": cifra["spearman_rho"],
                    "filas usadas": n,
                    "intervalo mínimo": None,
                    "intervalo máximo": None,
                    "valor p": (
                        _normalizar(contraste_r["spearman_p"])
                        if "spearman_p" in contraste_r
                        else None
                    ),
                }
            )
        columnas = (
            Columna("método", "texto"),
            Columna("coeficiente", "numero"),
            Columna("filas usadas", "entero"),
            Columna("intervalo mínimo", "numero"),
            Columna("intervalo máximo", "numero"),
            Columna("valor p", "numero"),
        )
        resultado = _resultado_base(
            "tabla",
            f"correlación {columna_x.nombre} × {columna_y.nombre} · {n} filas usadas",
        )
        resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas)) if filas else None
        resultado["cifra"] = cifra
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = len(filas)
        resultado["filas_usadas"] = n
        resultado["ausentes"] = ausentes
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        resultado["semilla"] = semilla_de(pieza)
        return resultado

    if n < 3:
        raise ErrorPiezaBanco(
            f"No hay correlación que calcular: solo {n} "
            f"{'fila tiene' if n == 1 else 'filas tienen'} las dos columnas "
            "y hacen falta al menos 3. Se enseñan las cuentas, sin conclusión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    r_pearson = _pearson(xs, ys)
    if r_pearson is None:
        constante = columna_x.nombre if len(set(xs)) == 1 else columna_y.nombre
        raise ErrorPiezaBanco(
            f"No hay correlación que calcular: «{constante}» vale lo mismo "
            "en todas las filas usadas, así que no sube ni baja con nada. "
            "Se enseñan las cuentas, sin conclusión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    rho = _pearson(_rangos(xs), _rangos(ys))
    cifra: dict[str, Any] = {"filas_usadas": n}
    if metodo in ("ambos", "pearson"):
        cifra["pearson_r"] = _normalizar(r_pearson)
    if metodo in ("ambos", "spearman") and rho is not None:
        cifra["spearman_rho"] = _normalizar(rho)
    avisos: list[str] = []
    if n < 10:
        avisos.append(
            f"Ojo: la correlación solo usa {n} filas; con tan pocas, un "
            "coeficiente alto puede ser azar: no saques conclusiones firmes."
        )
    empates = (n - len(set(xs))) + (n - len(set(ys)))
    if metodo in ("ambos", "spearman") and empates:
        avisos.append(
            "Hay valores repetidos (empates): Spearman los promedia en el "
            "rango y su valor p en R es aproximado, no exacto."
        )
    for nombre, valores in ((columna_x.nombre, xs), (columna_y.nombre, ys)):
        if n > 2 and statistics.pstdev(valores) > 0:
            media = statistics.fmean(valores)
            desviacion = statistics.pstdev(valores)
            extremos = sum(1 for v in valores if abs(v - media) > 3 * desviacion)
            if extremos:
                avisos.append(
                    f"Revisa: «{nombre}» tiene {extremos} "
                    f"{'valor extremo' if extremos == 1 else 'valores extremos'} "
                    "(a más de 3 desviaciones de su media). Pearson los nota "
                    "mucho; mira la dispersión con recta antes de concluir."
                )
    magnitud = abs(r_pearson)
    lectura = (
        "casi nula"
        if magnitud < 0.1
        else "débil"
        if magnitud < 0.3
        else "moderada"
        if magnitud < 0.5
        else "fuerte"
        if magnitud < 0.8
        else "muy fuerte"
    )
    supuestos.append(
        f"Pearson r = {formatear_numero_es(_normalizar(r_pearson))} con "
        f"{n} filas: relación en línea recta {lectura} en estas filas "
        "(regla orientativa; cuánto importa depende del tema). Pearson "
        "supone una relación recta y lo mueven los valores extremos."
    )
    if rho is not None and metodo in ("ambos", "spearman"):
        supuestos.append(
            f"Spearman rho = {formatear_numero_es(_normalizar(rho))}: la "
            "misma cuenta sobre rangos, así que mide si una sube cuando "
            "la otra sube aunque no sea en línea recta, y los extremos "
            "pesan menos. R no da intervalo para Spearman aquí; no se inventa."
        )
    motor_r = contexto.get("motor_r")
    correlacion_r = getattr(motor_r, "correlacion", None)
    if correlacion_r is None:
        raise _espera_r(
            parcial(avisos, cifra, sin_contraste_r=True),
            "Sin contraste: falta R (R no encontrado en este equipo); "
            "el coeficiente ya está y el resto funciona perfecto sin R. "
            "Descarga la última versión de R desde el enlace oficial de "
            "CRAN de este aviso, instálala y pulsa «Comprobar R».",
        )
    try:
        contraste_r.update(correlacion_r(tabla, columna_x.nombre, columna_y.nombre, metodo))
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan el coeficiente y los supuestos ya comprobados; "
                "el resto del banco sigue igual."
            )
        raise ErrorPiezaBanco(mensaje, datos=parcial(avisos, cifra, sin_contraste_r=True)) from None
    if "pearson_intervalo_min" in contraste_r and "pearson_intervalo_max" in contraste_r:
        cifra["intervalo_min"] = _normalizar(contraste_r["pearson_intervalo_min"])
        cifra["intervalo_max"] = _normalizar(contraste_r["pearson_intervalo_max"])
        supuestos.append(
            "Intervalo de confianza del 95 % para Pearson: de "
            f"{formatear_numero_es(cifra['intervalo_min'])} a "
            f"{formatear_numero_es(cifra['intervalo_max'])}. Si el intervalo "
            "incluye el cero, los datos también encajan con que no haya relación."
        )
    for clave, nombre in (("pearson_p", "Pearson"), ("spearman_p", "Spearman")):
        if clave in contraste_r:
            cifra[f"p_valor_{clave.split('_')[0]}"] = _normalizar(contraste_r[clave])
            supuestos.append(
                f"Valor p de {nombre} = "
                f"{formatear_p(_normalizar(contraste_r[clave]))}: dice "
                "cuánto encajaría un coeficiente así si en realidad no "
                "hubiera relación; no es un veredicto de «real» o «azar»."
            )
    return parcial(avisos, cifra)


def _numero_ecuacion(valor: float) -> str:
    """Coeficiente en llano sin leer cero lo que no es cero.

    El formato general redondea a dos decimales y un coeficiente de
    0,004 se leería «0», que es falso; aquí se añaden los decimales
    que hagan falta para que el número se vea, sin tocar el formato
    de los demás textos.
    """
    if valor == 0:
        return "0"
    if abs(valor) >= 0.01:
        return formatear_numero_es(_normalizar(valor))
    decimales = min(6, -math.floor(math.log10(abs(valor))) + 1)
    texto = f"{valor:.{decimales}f}".replace(".", ",")
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    if texto in ("0", "-0"):
        return "-<0,000001" if valor < 0 else "<0,000001"
    return texto


def _numero_sin_llegar_al_borde(valor: float, borde: float) -> str:
    """Número que no se lee el borde si no llega a él.

    Con dos decimales un R² de 0,9996 se leería «1» y su porcentaje
    «100 %», un ajuste perfecto que no es; se añaden decimales hasta
    que el número se ve sin llegar al borde. El borde de verdad
    (R² 1, 100 %, o el cero) se lee como siempre, y el caso normal
    conserva sus dos decimales.
    """
    if valor == borde:
        return formatear_numero_es(_normalizar(valor))
    for decimales in range(2, 11):
        texto = f"{valor:.{decimales}f}".replace(".", ",")
        if "," in texto:
            texto = texto.rstrip("0").rstrip(",")
        if float(texto.replace(",", ".")) != borde:
            return texto
    return f"<{formatear_numero_es(borde)}" if valor < borde else f">{formatear_numero_es(borde)}"


def _ecuacion_en_llano(
    respuesta: Columna,
    predictoras: list[Columna],
    coeficientes: list[float],
    r2: float,
) -> dict:
    """Titular y dos líneas: la ecuación y cuánto se mueve por unidad.

    Sin afirmar causa: el movimiento es «en estas filas», como ya
    dicen los supuestos de la pieza. Los coeficientes son los mismos
    que enseña la tabla de coeficientes, ya normalizados: el ruido
    binario de un coeficiente cero se lee «0» y «no se mueve», no
    una subida diminuta que la tabla no dice.
    """
    coeficientes = [_normalizar(coeficiente) for coeficiente in coeficientes]
    r2 = min(1.0, max(0.0, r2))

    def nombre_en_ecuacion(nombre: str) -> str:
        return f"«{nombre}»" if " " in nombre else nombre

    ecuacion = f"{nombre_en_ecuacion(respuesta.nombre)} ≈ {_numero_ecuacion(coeficientes[0])}"
    for columna, coeficiente in zip(predictoras, coeficientes[1:], strict=True):
        signo = "−" if coeficiente < 0 else "+"
        ecuacion += (
            f" {signo} {_numero_ecuacion(abs(coeficiente))}"
            f" × {nombre_en_ecuacion(columna.nombre)}"
        )
    frases = []
    for indice, (columna, coeficiente) in enumerate(
        zip(predictoras, coeficientes[1:], strict=True)
    ):
        arranque = "Por" if indice == 0 else "por"
        sujeto = f"«{respuesta.nombre}» " if indice == 0 else ""
        if coeficiente == 0:
            movimiento = "no se mueve"
        else:
            cantidad = _numero_ecuacion(abs(coeficiente))
            unidades = "una unidad" if cantidad == "1" else f"unas {cantidad} unidades"
            movimiento = f"{'sube' if coeficiente > 0 else 'baja'} {unidades}"
        frases.append(
            f"{arranque} cada unidad más de «{columna.nombre}», "
            f"{sujeto}{movimiento}"
        )
    lectura = "; ".join(frases)
    if len(predictoras) > 1:
        lectura += ", con lo demás quieto, en estas filas"
    else:
        lectura += " en estas filas"
    # R² y porcentaje con el mismo cuidado: ninguno se lee el borde
    # (1, 100 % o el cero) si el ajuste no llega a él.
    r2_texto = _numero_sin_llegar_al_borde(r2, 1 if r2 > 0.5 else 0)
    porcentaje = _numero_sin_llegar_al_borde(100 * r2, 100 if r2 > 0.5 else 0)
    lectura += (
        f". R² {r2_texto}: "
        f"el modelo explica el {porcentaje} % "
        f"de la variación de «{respuesta.nombre}»."
    )
    return {"titulo": "La ecuación en llano", "lineas": [ecuacion, lectura]}


def _ejecutar_regresion(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """Regresión lineal construible por variables, simple o múltiple.

    Coeficientes, R² y residuos fila a fila se calculan en la pieza
    (la tabla que pasa son los residuos, para inspeccionarlos y para
    el gráfico de residuos); errores estándar, t y valores p los da
    R con ``lm``. Sin R queda en espera en ámbar, enviable sin
    contraste inventado. Avisos de supuestos calculados, no inventados:
    colinealidad (VIF), residuos extremos y rangos de extrapolación.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    respuesta = _columna_o_error(tabla, str(parametros.get("columna_respuesta") or ""), pieza)
    predictoras = [_columna_o_error(tabla, nombre, pieza) for nombre in columnas_predictoras(pieza)]
    columnas = [respuesta, *predictoras]
    for columna in columnas:
        _numeros_de(tabla, columna)  # valores malos bloquean sin cifra
    usadas_filas: list[tuple[int, list[float]]] = []
    ausentes_por_columna = {columna.nombre: 0 for columna in columnas}
    for indice, fila in enumerate(tabla.filas, start=1):
        valores: list[float] = []
        completa = True
        for columna in columnas:
            valor = fila.get(columna.nombre)
            if es_vacio(valor):
                ausentes_por_columna[columna.nombre] += 1
                completa = False
            else:
                valores.append(_numero_de(valor, columna))
        if completa:
            usadas_filas.append((indice, valores))
    n = len(usadas_filas)
    ausentes = len(tabla.filas) - n
    k = len(predictoras) + 1
    detalle_ausentes = ", ".join(
        f"{cuantos} sin «{nombre}»" for nombre, cuantos in ausentes_por_columna.items() if cuantos
    )
    supuestos: list[str] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas (con todas las "
        f"columnas del modelo): {n}; fuera por valor vacío: {ausentes}"
        + (f" ({detalle_ausentes})" if detalle_ausentes else "")
        + ".",
        "El modelo supone que «"
        + respuesta.nombre
        + "» se mueve en línea recta con "
        + ", ".join(f"«{c.nombre}»" for c in predictoras)
        + ", que cada fila es independiente y, para los valores p e "
        "intervalos de R, que los residuos tienen forma de campana y "
        "dispersión parecida en todo el rango. Mira el gráfico de "
        "residuos: un embudo o una curva dicen que eso no se cumple.",
        "Regresión no es causa: un coeficiente dice cuánto se mueve «"
        + respuesta.nombre
        + "» en estas filas cuando la otra columna sube una unidad y "
        "las demás se quedan; no prueba que la mueva.",
    ]
    contraste_r: dict[str, float] = {}
    coeficientes: list[float] = []
    ecuacion: dict | None = None

    def parcial(
        avisos: list[str],
        cifra: dict | None,
        tabla_residuos: dict | None = None,
        sin_contraste_r: bool = False,
    ) -> dict:
        filas_coef = []
        terminos = ["constante", *[c.nombre for c in predictoras]]
        for i, termino in enumerate(terminos):
            if i >= len(coeficientes):
                break
            filas_coef.append(
                {
                    "término": termino,
                    "coeficiente": _normalizar(coeficientes[i]),
                    "error estándar": (
                        _normalizar(contraste_r[f"coef_{i}_error"])
                        if f"coef_{i}_error" in contraste_r
                        else None
                    ),
                    "t": (
                        _normalizar(contraste_r[f"coef_{i}_t"])
                        if f"coef_{i}_t" in contraste_r
                        else None
                    ),
                    "valor p": (
                        _normalizar(contraste_r[f"coef_{i}_p"])
                        if f"coef_{i}_p" in contraste_r
                        else None
                    ),
                }
            )
        resultado = _resultado_base(
            "tabla",
            f"regresión de {respuesta.nombre} · {n} filas usadas",
        )
        resultado["tabla"] = tabla_residuos
        resultado["tabla_coeficientes"] = (
            _tabla_a_dict(
                Tabla(
                    (
                        Columna("término", "texto"),
                        Columna("coeficiente", "numero"),
                        Columna("error estándar", "numero"),
                        Columna("t", "numero"),
                        Columna("valor p", "numero"),
                    ),
                    filas_coef,
                )
            )
            if filas_coef
            else None
        )
        resultado["cifra"] = cifra
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = n if tabla_residuos else 0
        resultado["filas_usadas"] = n
        resultado["ausentes"] = ausentes
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        resultado["ecuacion"] = ecuacion
        resultado["semilla"] = semilla_de(pieza)
        return resultado

    if n <= k:
        raise ErrorPiezaBanco(
            f"No hay regresión que calcular: quedan {n} filas usadas y el "
            f"modelo tiene {k} coeficientes (constante y "
            f"{len(predictoras)} {'columna' if len(predictoras) == 1 else 'columnas'} "
            "que explican); hacen falta más filas que coeficientes para "
            "que queden residuos que mirar. Se enseñan las cuentas, sin conclusión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    y = [valores[0] for _, valores in usadas_filas]
    if len(set(y)) == 1:
        raise ErrorPiezaBanco(
            f"No hay regresión que calcular: «{respuesta.nombre}» vale lo "
            "mismo en todas las filas usadas, así que no hay variación "
            "que explicar. Se enseñan las cuentas, sin conclusión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    diseno = [[1.0, *valores[1:]] for _, valores in usadas_filas]
    ajuste = _ols(diseno, y)
    if ajuste is None:
        raise ErrorPiezaBanco(
            "No hay coeficientes únicos: una de las columnas que explican "
            "es combinación exacta de las otras o vale siempre lo mismo "
            "(colinealidad exacta). Quita la columna repetida y vuelve a "
            "ejecutar; se enseñan las cuentas, sin conclusión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    coeficientes = ajuste
    ajustados = _ajustados(diseno, coeficientes)
    residuos = [real - ajustado for real, ajustado in zip(y, ajustados, strict=True)]
    media_y = statistics.fmean(y)
    sst = math.fsum((valor - media_y) ** 2 for valor in y)
    sse = math.fsum(residuo**2 for residuo in residuos)
    r2 = 1 - sse / sst if sst > 0 else 0.0
    ecuacion = _ecuacion_en_llano(respuesta, predictoras, coeficientes, r2)
    r2_ajustado = 1 - (1 - r2) * (n - 1) / (n - k)
    sigma = math.sqrt(sse / (n - k))
    nombres_usados = {c.nombre for c in columnas} | {"fila"}
    nombre_ajustado = "ajustado" if "ajustado" not in nombres_usados else "valor ajustado"
    nombre_residuo = "residuo" if "residuo" not in nombres_usados else "residuo del modelo"
    filas_residuos = []
    for (indice, valores), ajustado, residuo in zip(usadas_filas, ajustados, residuos, strict=True):
        fila_residuo: dict[str, Any] = {"fila": indice, respuesta.nombre: _normalizar(valores[0])}
        for columna, valor in zip(predictoras, valores[1:], strict=True):
            fila_residuo[columna.nombre] = _normalizar(valor)
        fila_residuo[nombre_ajustado] = _normalizar(ajustado)
        fila_residuo[nombre_residuo] = _normalizar(residuo)
        filas_residuos.append(fila_residuo)
    columnas_residuos = (
        (Columna("fila", "entero"), Columna(respuesta.nombre, "numero"))
        + tuple(Columna(c.nombre, "numero") for c in predictoras)
        + (Columna(nombre_ajustado, "numero"), Columna(nombre_residuo, "numero"))
    )
    tabla_residuos = _tabla_a_dict(Tabla(columnas_residuos, filas_residuos))
    cifra: dict[str, Any] = {
        "r2": _normalizar(r2),
        "r2_ajustado": _normalizar(r2_ajustado),
        "sigma_residuos": _normalizar(sigma),
        "constante": _normalizar(coeficientes[0]),
        "filas_usadas": n,
    }
    avisos: list[str] = []
    if n < 10 * k:
        avisos.append(
            f"Ojo: {n} filas usadas para {k} coeficientes es poco "
            "(regla orientativa: unas 10 filas por coeficiente); los "
            "coeficientes pueden moverse mucho con filas nuevas."
        )
    if sigma <= 1e-9 * max(1.0, statistics.pstdev(y)):
        avisos.append(
            "El ajuste es perfecto en estas filas (residuos cero): suele "
            "ser una columna calculada desde las otras, no un "
            "descubrimiento; los valores p de R no significan nada aquí."
        )
    else:
        extremos = sum(1 for residuo in residuos if abs(residuo) > 3 * sigma)
        if extremos:
            avisos.append(
                f"Revisa: {extremos} "
                f"{'residuo extremo' if extremos == 1 else 'residuos extremos'} "
                "(a más de 3 veces la dispersión típica del residuo). "
                "Están en la tabla de residuos, contados y sin quitar: "
                "mira esas filas antes de concluir."
            )
    if len(predictoras) >= 2:
        for j, columna in enumerate(predictoras):
            objetivo = [valores[1 + j] for _, valores in usadas_filas]
            otros = [m for m in range(len(predictoras)) if m != j]
            diseno_otros = [[1.0, *[valores[1 + m] for m in otros]] for _, valores in usadas_filas]
            ajuste_otros = _ols(diseno_otros, objetivo)
            if ajuste_otros is None:
                continue
            ajustados_otros = _ajustados(diseno_otros, ajuste_otros)
            sst_otros = math.fsum((valor - statistics.fmean(objetivo)) ** 2 for valor in objetivo)
            if sst_otros <= 0:
                continue
            r2_otros = (
                1
                - math.fsum(
                    (real - ajustado) ** 2
                    for real, ajustado in zip(objetivo, ajustados_otros, strict=True)
                )
                / sst_otros
            )
            if r2_otros >= 0.999:
                avisos.append(
                    f"Revisa: «{columna.nombre}» casi se puede calcular "
                    "desde las demás columnas que explican (colinealidad "
                    "casi exacta): su coeficiente es inestable y no se "
                    "puede leer por separado."
                )
            elif r2_otros > 0.8:
                vif = 1 / (1 - r2_otros)
                avisos.append(
                    f"Revisa: «{columna.nombre}» se parece mucho a las "
                    f"demás columnas que explican (VIF "
                    f"{formatear_numero_es(_normalizar(vif))}, por encima "
                    "de 5): su coeficiente puede cambiar mucho si quitas "
                    "o añades una columna parecida."
                )
    rangos = ", ".join(
        f"«{columna.nombre}» entre "
        f"{formatear_numero_es(_normalizar(min(valores[1 + j] for _, valores in usadas_filas)))} "
        f"y {formatear_numero_es(_normalizar(max(valores[1 + j] for _, valores in usadas_filas)))}"
        for j, columna in enumerate(predictoras)
    )
    supuestos.append(
        f"R² = {_numero_sin_llegar_al_borde(r2, 1 if r2 > 0.5 else 0)} (ajustado "
        f"{_numero_sin_llegar_al_borde(r2_ajustado, 1 if r2_ajustado > 0.5 else 0)}): el modelo "
        f"explica el {_numero_sin_llegar_al_borde(100 * r2, 100 if r2 > 0.5 else 0)} % de "
        f"la variación de «{respuesta.nombre}» en estas {n} filas; el "
        "resto queda en los residuos. Fuera de los rangos vistos ("
        + rangos
        + ") el modelo extrapola y no hay datos que lo respalden."
    )
    for columna, coeficiente in zip(predictoras, coeficientes[1:], strict=True):
        supuestos.append(
            f"«{columna.nombre}»: coeficiente "
            f"{formatear_numero_es(_normalizar(coeficiente))}; cuando sube "
            f"una unidad y lo demás se queda, «{respuesta.nombre}» se "
            "mueve eso en estas filas."
        )
    motor_r = contexto.get("motor_r")
    regresion_r = getattr(motor_r, "regresion", None)
    if regresion_r is None:
        resultado = parcial(avisos, cifra, tabla_residuos, sin_contraste_r=True)
        resultado["grafico"] = _grafico_residuos(ajustados, residuos)
        raise _espera_r(
            resultado,
            "Sin contraste: falta R (R no encontrado en este equipo); "
            "el ajuste y los residuos ya están y el resto funciona "
            "perfecto sin R. Descarga la última versión de R desde el "
            "enlace oficial de CRAN de este aviso, instálala y pulsa "
            "«Comprobar R».",
        )
    try:
        contraste_r.update(regresion_r(tabla, respuesta.nombre, [c.nombre for c in predictoras]))
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan el ajuste, los residuos y los supuestos ya "
                "comprobados; el resto del banco sigue igual."
            )
        resultado = parcial(avisos, cifra, tabla_residuos, sin_contraste_r=True)
        resultado["grafico"] = _grafico_residuos(ajustados, residuos)
        raise ErrorPiezaBanco(mensaje, datos=resultado) from None
    if "p_modelo" in contraste_r:
        cifra["p_valor_modelo"] = _normalizar(contraste_r["p_modelo"])
        supuestos.append(
            "Valor p del modelo en conjunto = "
            f"{formatear_p(cifra['p_valor_modelo'])}: dice cuánto "
            "encajaría un ajuste así si ninguna columna explicara nada; "
            "no es un veredicto y no sustituye a mirar los residuos."
        )
    resultado = parcial(avisos, cifra, tabla_residuos)
    resultado["grafico"] = _grafico_residuos(ajustados, residuos)
    resultado["resumen"] = (
        f"regresión de {respuesta.nombre} · R² "
        f"{_numero_sin_llegar_al_borde(r2, 1 if r2 > 0.5 else 0)} · {n} filas usadas"
    )
    return resultado


def _grafico_residuos(ajustados: list[float], residuos: list[float]) -> dict:
    """Gráfico de residuos contra ajustado, con su línea de cero."""
    return {
        "tipo": "residuos",
        "columna_x": "ajustado",
        "columna_y": "residuo",
        "puntos": [
            {"x": _normalizar(ajustado), "y": _normalizar(residuo)}
            for ajustado, residuo in zip(ajustados, residuos, strict=True)
        ],
        "linea_cero": True,
    }


def _ejecutar_serie_temporal(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """Serie temporal: tendencia, media móvil, estacional y previsión.

    Modelo aditivo sencillo y declarado: tendencia en línea recta más
    índice estacional por posición del periodo, ajustado por mínimos
    cuadrados en la pieza; la previsión puntual sale de ese modelo y
    su intervalo de predicción del 95 % lo da R (``predict.lm``).
    Sin R queda en espera en ámbar, enviable sin intervalo inventado.
    La previsión supone que el patrón sigue: no promete acierto.
    """
    from datetime import timedelta

    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_tiempo = _columna_o_error(tabla, str(parametros.get("columna_tiempo") or ""), pieza)
    columna_valor = _columna_o_error(tabla, str(parametros.get("columna_valor") or ""), pieza)
    _numeros_de(tabla, columna_valor)
    periodo = entero_param(pieza, "periodo_estacional", 12) or 0
    pasos = entero_param(pieza, "pasos_prevision", 3) or 3
    ventana_param = entero_param(pieza, "ventana_media_movil", 0) or 0
    puntos: list[tuple[float, str, float, Any]] = []
    ausentes_tiempo = ausentes_valor = ausentes_ambas = 0
    malos_tiempo: list[Any] = []
    for fila in tabla.filas:
        tiempo_crudo = fila.get(columna_tiempo.nombre)
        valor_crudo = fila.get(columna_valor.nombre)
        if es_vacio(tiempo_crudo) and es_vacio(valor_crudo):
            ausentes_ambas += 1
            continue
        if es_vacio(tiempo_crudo):
            ausentes_tiempo += 1
            continue
        if es_vacio(valor_crudo):
            ausentes_valor += 1
            continue
        clave: float | None = None
        fecha = None
        try:
            clave = _numero_de(tiempo_crudo, columna_tiempo)
        except ValueError:
            fecha = interpretar_fecha(str(tiempo_crudo).strip())
            if fecha is not None:
                clave = float(fecha.toordinal())
        if clave is None:
            malos_tiempo.append(tiempo_crudo)
            continue
        puntos.append(
            (
                clave,
                etiqueta_grupo(tiempo_crudo),
                _numero_de(valor_crudo, columna_valor),
                fecha,
            )
        )
    if malos_tiempo:
        raise ErrorPiezaBanco(
            f"La columna del tiempo «{columna_tiempo.nombre}» lleva "
            f"valores que no son fecha ni número, por ejemplo "
            f"«{str(malos_tiempo[0])[:60]}». Corrige esos valores en "
            "«3 · Trabajo» o elige otra columna; no se ha calculado nada."
        )
    puntos.sort(key=lambda punto: punto[0])
    n = len(puntos)
    ausentes = ausentes_tiempo + ausentes_valor + ausentes_ambas
    supuestos: list[str] = [
        f"Filas que llegan: {len(tabla.filas)}; usadas en la serie: {n}; "
        f"fuera por valor vacío: {ausentes} ({ausentes_tiempo} sin "
        f"«{columna_tiempo.nombre}», {ausentes_valor} sin "
        f"«{columna_valor.nombre}» y {ausentes_ambas} sin ninguna de las dos).",
        "La serie se ordena por «"
        + columna_tiempo.nombre
        + "» y el modelo supone pasos regulares (cada fila, un paso): "
        "si faltan periodos en medio, la tendencia y la estacionalidad "
        "se leen por orden de filas, no por calendario.",
        "Previsión sencilla y declarada: tendencia en línea recta"
        + (" más patrón estacional que se repite" if periodo >= 2 else "")
        + ", suponiendo que el patrón sigue igual. No promete acierto: "
        "un cambio de patrón la deja fuera, intervalo incluido.",
    ]
    contraste_r: dict[str, float] = {}
    estado_modelo: dict[str, Any] = {}

    def parcial(avisos: list[str], cifra: dict | None, sin_contraste_r: bool = False) -> dict:
        resultado = _resultado_base(
            "grafico",
            f"serie de {columna_valor.nombre} · {n} pasos · previsión {pasos}",
        )
        resultado["tabla"] = estado_modelo.get("tabla")
        resultado["grafico"] = estado_modelo.get("grafico")
        resultado["cifra"] = cifra
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = (n + pasos) if estado_modelo.get("tabla") else 0
        resultado["filas_usadas"] = n
        resultado["ausentes"] = ausentes
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        resultado["semilla"] = semilla_de(pieza)
        return resultado

    if n < 3:
        raise ErrorPiezaBanco(
            f"No hay serie que ajustar: solo {n} "
            f"{'fila tiene' if n == 1 else 'filas tienen'} tiempo y valor "
            "y hacen falta al menos 3 pasos. Se enseñan las cuentas, sin previsión.",
            datos=parcial([], {"filas_usadas": n}),
        )
    claves = [punto[0] for punto in puntos]
    if len(set(claves)) != n:
        repetidos = sorted({punto[1] for punto in puntos if claves.count(punto[0]) > 1})
        raise ErrorPiezaBanco(
            "No hay serie que ajustar: el tiempo se repite en "
            + ", ".join(f"«{etiqueta}»" for etiqueta in repetidos[:5])
            + ". Agrupa antes a un valor por paso (por ejemplo con "
            "«Agrupar y resumir»); no se ha sumado ni promediado nada en silencio.",
            datos=parcial([], {"filas_usadas": n}),
        )
    valores = [punto[2] for punto in puntos]
    diferencias = [claves[i + 1] - claves[i] for i in range(n - 1)]
    paso_tipico = statistics.median(diferencias)
    avisos: list[str] = []
    huecos = sum(1 for diferencia in diferencias if diferencia > 1.5 * paso_tipico)
    if huecos:
        avisos.append(
            f"Revisa: hay {huecos} "
            f"{'salto' if huecos == 1 else 'saltos'} de tiempo más grandes "
            "que el paso típico (huecos en la serie). El modelo cuenta "
            "filas, no calendario: si falta un periodo, la estacionalidad "
            "se desplaza."
        )
    estacional = periodo >= 2 and n >= 2 * periodo and n > periodo + 2
    if periodo >= 2 and not estacional:
        avisos.append(
            f"Con {n} pasos no se puede estimar un patrón estacional de "
            f"periodo {periodo} (hacen falta al menos {2 * periodo} pasos, "
            "dos vueltas completas): se ajusta solo la tendencia y la "
            "columna «estacional» queda a cero, declarado."
        )
    periodo_efectivo = periodo if estacional else 0

    def diseno_de(t: int) -> list[float]:
        fila_diseno = [1.0, float(t)]
        if estacional:
            posicion = (t - 1) % periodo + 1
            fila_diseno += [1.0 if posicion == p else 0.0 for p in range(2, periodo + 1)]
        return fila_diseno

    diseno = [diseno_de(t) for t in range(1, n + 1)]
    coeficientes = _ols(diseno, valores)
    if coeficientes is None:
        raise ErrorPiezaBanco(
            "No se ha podido ajustar la serie con estos datos. Revisa el "
            "periodo estacional o junta más pasos; se enseñan las cuentas, "
            "sin previsión.",
            datos=parcial(avisos, {"filas_usadas": n}),
        )
    ajustados = _ajustados(diseno, coeficientes)
    residuos = [valor - ajustado for valor, ajustado in zip(valores, ajustados, strict=True)]
    grados = n - len(coeficientes)
    sigma = math.sqrt(math.fsum(r**2 for r in residuos) / grados) if grados > 0 else 0.0
    if estacional:
        indices = [0.0, *coeficientes[2:]]
        media_indices = statistics.fmean(indices)
        estacional_de = lambda t: indices[(t - 1) % periodo] - media_indices  # noqa: E731
        tendencia_de = lambda t: coeficientes[0] + coeficientes[1] * t + media_indices  # noqa: E731
    else:
        estacional_de = lambda t: 0.0  # noqa: E731
        tendencia_de = lambda t: coeficientes[0] + coeficientes[1] * t  # noqa: E731
    ventana = ventana_param or (periodo if periodo >= 2 else 3)
    if ventana > n:
        avisos.append(
            f"La ventana de la media móvil ({ventana}) es mayor que la "
            f"serie ({n} pasos): se usa {n} y solo el centro tiene valor."
        )
        ventana = n
    media_movil: list[float | None] = []
    mitad = ventana // 2
    for i in range(n):
        inicio = i - mitad if ventana % 2 == 1 else i - ventana // 2 + 1
        fin = inicio + ventana
        if inicio < 0 or fin > n:
            media_movil.append(None)
        else:
            media_movil.append(statistics.fmean(valores[inicio:fin]))
    previsiones = [_ajustados([diseno_de(t)], coeficientes)[0] for t in range(n + 1, n + pasos + 1)]
    es_fecha = puntos[-1][3] is not None
    etiquetas_futuras: list[str] = []
    for paso in range(1, pasos + 1):
        if es_fecha:
            fecha_futura = puntos[-1][3] + timedelta(days=round(paso_tipico) * paso)
            etiquetas_futuras.append(fecha_futura.isoformat())
        else:
            etiquetas_futuras.append(
                formatear_numero_es(_normalizar(claves[-1] + paso_tipico * paso))
            )
    if es_fecha and len(set(diferencias)) > 1:
        avisos.append(
            "Las fechas futuras se calculan con el paso típico de la "
            "serie: si tus pasos son meses, la fecha exacta puede "
            "correrse unos días; la previsión es por paso, no por día."
        )
    if pasos > max(1, n // 2):
        avisos.append(
            f"Ojo: prever {pasos} pasos con {n} de historia es mirar "
            "lejos; cuanto más lejos, menos dice la previsión."
        )
    supuestos.append(
        f"Tendencia: {formatear_numero_es(_normalizar(coeficientes[1]))} "
        f"por paso en estos {n} pasos. Dispersión típica del resto "
        f"(sigma): {formatear_numero_es(_normalizar(sigma))}."
        + (
            " La descomposición es aditiva: valor = tendencia + "
            "estacional + resto, y cada columna está en la tabla."
            if estacional
            else ""
        )
    )

    def construir_tabla_y_grafico() -> None:
        filas: list[dict] = []
        for i, punto in enumerate(puntos):
            t = i + 1
            filas.append(
                {
                    columna_tiempo.nombre: punto[1],
                    columna_valor.nombre: _normalizar(punto[2]),
                    "tendencia": _normalizar(tendencia_de(t)),
                    "media móvil": (
                        _normalizar(media_movil[i]) if media_movil[i] is not None else None
                    ),
                    "estacional": _normalizar(estacional_de(t)),
                    "ajustado": _normalizar(ajustados[i]),
                    "resto": _normalizar(residuos[i]),
                    "previsión": None,
                    "intervalo mínimo": None,
                    "intervalo máximo": None,
                }
            )
        puntos_grafico = [
            {"x": punto[1], "y": _normalizar(punto[2]), "serie": "valor"} for punto in puntos
        ]
        banda: list[dict] = []
        for paso in range(1, pasos + 1):
            t = n + paso
            intervalo_min = contraste_r.get(f"prev_{paso}_min")
            intervalo_max = contraste_r.get(f"prev_{paso}_max")
            filas.append(
                {
                    columna_tiempo.nombre: etiquetas_futuras[paso - 1],
                    columna_valor.nombre: None,
                    "tendencia": _normalizar(tendencia_de(t)),
                    "media móvil": None,
                    "estacional": _normalizar(estacional_de(t)),
                    "ajustado": None,
                    "resto": None,
                    "previsión": _normalizar(previsiones[paso - 1]),
                    "intervalo mínimo": (
                        _normalizar(intervalo_min) if intervalo_min is not None else None
                    ),
                    "intervalo máximo": (
                        _normalizar(intervalo_max) if intervalo_max is not None else None
                    ),
                }
            )
            puntos_grafico.append(
                {
                    "x": etiquetas_futuras[paso - 1],
                    "y": _normalizar(previsiones[paso - 1]),
                    "serie": "previsión",
                }
            )
            if intervalo_min is not None and intervalo_max is not None:
                banda.append(
                    {
                        "x": etiquetas_futuras[paso - 1],
                        "min": _normalizar(intervalo_min),
                        "max": _normalizar(intervalo_max),
                    }
                )
        # Duración (minutos) y porcentaje (puntos) conservan su tipo:
        # como «numero» a secas, la previsión de 570 dejaba de leerse
        # 9h 30min y el gráfico siguiente la trataba como cantidad.
        tipo_valor = (
            columna_valor.tipo if columna_valor.tipo in ("duracion", "porcentaje") else "numero"
        )
        columnas = (
            Columna(columna_tiempo.nombre, "texto"),
            Columna(columna_valor.nombre, tipo_valor),
            Columna("tendencia", tipo_valor),
            Columna("media móvil", tipo_valor),
            Columna("estacional", tipo_valor),
            Columna("ajustado", tipo_valor),
            Columna("resto", tipo_valor),
            Columna("previsión", tipo_valor),
            Columna("intervalo mínimo", tipo_valor),
            Columna("intervalo máximo", tipo_valor),
        )
        estado_modelo["tabla"] = _tabla_a_dict(Tabla(columnas, filas))
        estado_modelo["grafico"] = {
            "tipo": "serie_prevision",
            "columna_x": columna_tiempo.nombre,
            "columna_y": columna_valor.nombre,
            "puntos": puntos_grafico,
            "banda": banda,
        }

    construir_tabla_y_grafico()
    cifra: dict[str, Any] = {
        "pendiente_por_paso": _normalizar(coeficientes[1]),
        "prevision_siguiente": _normalizar(previsiones[0]),
        "sigma_residuos": _normalizar(sigma),
        "periodo_estacional": periodo_efectivo,
        "filas_usadas": n,
    }
    motor_r = contexto.get("motor_r")
    serie_r = getattr(motor_r, "serie_temporal", None)
    if serie_r is None:
        raise _espera_r(
            parcial(avisos, cifra, sin_contraste_r=True),
            "Sin intervalo: falta R (R no encontrado en este equipo); "
            "la serie y la previsión puntual ya están y el resto "
            "funciona perfecto sin R. Descarga la última versión de R "
            "desde el enlace oficial de CRAN de este aviso, instálala "
            "y pulsa «Comprobar R».",
        )
    try:
        contraste_r.update(serie_r(valores, periodo_efectivo, pasos))
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan la serie, la descomposición y la previsión "
                "puntual ya calculadas; el resto del banco sigue igual."
            )
        raise ErrorPiezaBanco(mensaje, datos=parcial(avisos, cifra, sin_contraste_r=True)) from None
    construir_tabla_y_grafico()
    # El margen viaja también en la cifra: quien conecte la salida de
    # cifra recibe la previsión siguiente con su intervalo, no sola.
    if "prev_1_min" in contraste_r and "prev_1_max" in contraste_r:
        cifra["prevision_siguiente_intervalo_min"] = _normalizar(
            contraste_r["prev_1_min"]
        )
        cifra["prevision_siguiente_intervalo_max"] = _normalizar(
            contraste_r["prev_1_max"]
        )
    supuestos.append(
        "Previsión del paso siguiente: "
        f"{formatear_numero_es(cifra['prevision_siguiente'])}"
        + (
            ", con margen del 95 % entre "
            f"{formatear_numero_es(cifra['prevision_siguiente_intervalo_min'])} y "
            f"{formatear_numero_es(cifra['prevision_siguiente_intervalo_max'])}"
            if "prevision_siguiente_intervalo_min" in cifra
            else ""
        )
        + ". Intervalo de predicción del 95 % de R en la tabla, en la "
        "banda del gráfico y en la cifra: incluye el ruido de cada "
        "paso, no solo la duda de la tendencia, y aun así supone que "
        "el patrón sigue. Si el valor real cae fuera, el patrón ha "
        "cambiado."
    )
    return parcial(avisos, cifra)
