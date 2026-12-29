"""Ejecución de gráficos y texto para el Dashboard."""

import math
import re
from typing import Any

from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    error_valores_que_no_encajan,
    es_vacio,
    etiqueta_canonica,
    etiqueta_grupo,
)

from .catalogo_base import (
    _PATRON_HUECO,
    _PATRON_PALABRA,
    PALABRAS_VACIAS_ES,
    _clave_palabra,
    _decimal_param,
)
from .codigo_r_generado import codigo_r_generado
from .ejecucion_codigo_grafico import _ejecutar_grafico_presentacion
from .ejecucion_entrada import (
    _columna_o_error,
    _entrada_tabla,
    _numero_de,
    _numeros_de,
    _resultado_base,
    _tipo_numerico,
)
from .ejecucion_resumir_comparar import _espera_r, _rangos
from .grafo import (
    ErrorPiezaBanco,
    _normalizar,
    _tabla_a_dict,
    entero_param,
    formatear_numero_es,
    formatear_p,
    semilla_de,
    tabla_de_entrada,
)


def _ejecutar_grafico(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    tipo_grafico = str(parametros.get("tipo_grafico") or "barras")
    if tipo_grafico not in ("barras", "linea", "dispersion"):
        return _ejecutar_grafico_presentacion(pieza, entradas)
    columna_x = _columna_o_error(tabla, str(parametros.get("columna_x") or ""), pieza)
    columna_y = _columna_o_error(tabla, str(parametros.get("columna_y") or ""), pieza)
    pares_y, ausentes_y = _numeros_de(tabla, columna_y)
    # Una sola dimensión extra (región en región×mes) es el
    # corte ya calculado: viaja en la tabla y se declara, para
    # que la tarjeta del Dashboard traiga su desplegable y la
    # región no desaparezca en silencio entre meses repetidos.
    extras = [
        c for c in tabla.columnas
        if c.nombre not in (columna_x.nombre, columna_y.nombre)
        and c.tipo not in ("numero", "entero", "porcentaje", "decimal")
    ]
    columna_corte = extras[0] if tipo_grafico in ("barras", "linea") \
        and len(extras) == 1 and len({
        str(f.get(extras[0].nombre)) for f in tabla.filas
        if not es_vacio(f.get(extras[0].nombre))}) >= 2 else None
    puntos: list[dict[str, Any]] = []
    ausentes_x = 0
    malos_x: list[Any] = []
    for fila, numero_y in pares_y:
        valor_x = fila.get(columna_x.nombre)
        if es_vacio(valor_x):
            ausentes_x += 1
            continue
        if tipo_grafico == "dispersion":
            try:
                numero_x = _numero_de(valor_x, columna_x)
            except ValueError:
                malos_x.append(valor_x)
                continue
            puntos.append({"x": _normalizar(numero_x), "y": _normalizar(numero_y)})
        else:
            punto = {"x": etiqueta_grupo(valor_x),
                     "y": _normalizar(numero_y)}
            if columna_corte is not None:
                punto["grupo"] = etiqueta_grupo(
                    fila.get(columna_corte.nombre))
            puntos.append(punto)
    if malos_x:
        raise ErrorPiezaBanco(
            str(error_valores_que_no_encajan(columna_x.nombre, malos_x, _tipo_numerico(columna_x)))
        )
    ausentes = ausentes_y + ausentes_x
    filas_exactas = [
        ({columna_corte.nombre: punto["grupo"],
          columna_x.nombre: punto["x"],
          columna_y.nombre: punto["y"]}
         if columna_corte is not None else
         {columna_x.nombre: punto["x"],
          columna_y.nombre: punto["y"]})
        for punto in puntos
    ]
    columnas = (
        ((columna_corte,) if columna_corte is not None else ())
        + (Columna(columna_x.nombre,
                   "numero" if tipo_grafico == "dispersion" else "texto"),
           Columna(columna_y.nombre, "numero"))
    )
    resultado = _resultado_base("grafico", f"gráfico de {tipo_grafico} · {len(puntos)} puntos")
    resultado["tabla"] = _tabla_a_dict(Tabla(columnas, filas_exactas))
    resultado["grafico"] = {
        "tipo": tipo_grafico,
        "columna_x": columna_x.nombre,
        "columna_y": columna_y.nombre,
        "puntos": puntos,
    }
    if columna_corte is not None:
        resultado["grafico"]["columna_grupo"] = columna_corte.nombre
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(puntos)
    resultado["filas_usadas"] = len(puntos)
    resultado["ausentes"] = ausentes
    if ausentes:
        resultado["avisos"].append(
            f"El gráfico dibuja {len(puntos)} de {len(tabla.filas)} filas: "
            f"{ausentes} quedan fuera por valor vacío "
            f"({ausentes_y} sin «{columna_y.nombre}» y {ausentes_x} sin "
            f"«{columna_x.nombre}»). La tabla exacta lleva solo "
            "los puntos dibujados."
        )
    if not puntos:
        resultado["avisos"].append(
            "No hay puntos que dibujar con estas columnas; revisa la tabla que llega a esta pieza."
        )
    if tipo_grafico == "barras" and len(puntos) > 30:
        # Muchas categorías: cada barra lleva su etiqueta y su
        # cifra exacta; sin prometer una tabla vecina que en el
        # Dashboard no existe (solo llega lo conectado).
        resultado["avisos"].append(
            f"Hay {len(puntos)} categorías: cada barra lleva su "
            "etiqueta y su cifra exacta, y la lista entera se lee "
            "bajando. Si quieres comparar de un vistazo, agrupa "
            "antes las categorías pequeñas."
        )
    return resultado


def _ejecutar_palabras(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """«Contar palabras repetidas»: contar palabras, en vivo y sin R.

    Tokeniza cada respuesta en palabras (letras; los números y la
    puntuación separan y no cuentan), las cuenta sin mayúsculas ni
    acentos enseñando la escritura más frecuente, quita las vacías
    de la lista visible si así se pide y dice en cuántas respuestas
    sale cada una. No lematiza ni entiende negaciones, y lo declara.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna = _columna_o_error(tabla, str(parametros.get("columna_texto") or ""), pieza)
    top_n = entero_param(pieza, "top_n", 20) or 20
    minimo_letras = entero_param(pieza, "minimo_letras", 3) or 3
    quitar_vacias = str(parametros.get("quitar_vacias") or "si") == "si"
    lista_vacias = parametros.get("palabras_vacias")
    if isinstance(lista_vacias, str) and lista_vacias.strip():
        vacias = {
            _clave_palabra(trozo.strip())
            for trozo in re.split(r"[,\s]+", lista_vacias)
            if trozo.strip()
        }
    else:
        vacias = {_clave_palabra(palabra) for palabra in PALABRAS_VACIAS_ES}
    conteo: dict[str, int] = {}
    respuestas_con: dict[str, int] = {}
    escrituras: dict[str, dict[str, int]] = {}
    usadas = 0
    ausentes = 0
    palabras_totales = 0
    quitadas_vacias = 0
    quitadas_cortas = 0
    for fila in tabla.filas:
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            ausentes += 1
            continue
        usadas += 1
        en_esta: set[str] = set()
        for palabra in _PATRON_PALABRA.findall(str(valor)):
            clave = _clave_palabra(palabra)
            if len(clave) < minimo_letras:
                quitadas_cortas += 1
                continue
            if quitar_vacias and clave in vacias:
                quitadas_vacias += 1
                continue
            palabras_totales += 1
            conteo[clave] = conteo.get(clave, 0) + 1
            en_esta.add(clave)
            forma = palabra.casefold()
            escrituras.setdefault(clave, {})[forma] = (
                escrituras.setdefault(clave, {}).get(forma, 0) + 1
            )
        for clave in en_esta:
            respuestas_con[clave] = respuestas_con.get(clave, 0) + 1
    if not usadas:
        raise ErrorPiezaBanco(
            f"«{columna.nombre}» está vacía en todas las filas que "
            "llegan: no hay respuestas de las que contar palabras."
        )
    if not conteo:
        raise ErrorPiezaBanco(
            "No queda ninguna palabra que contar en «"
            + columna.nombre
            + f"»: {quitadas_vacias} vacías quitadas y {quitadas_cortas} "
            f"por debajo de {minimo_letras} letras. Baja el mínimo o "
            "deja de quitar las vacías para verlas."
        )
    ordenadas = sorted(conteo.items(), key=lambda par: (-par[1], par[0]))
    filas_tabla = []
    for clave, veces in ordenadas[:top_n]:
        forma = max(escrituras[clave].items(), key=lambda par: (par[1], par[0]))[0]
        filas_tabla.append(
            {
                "palabra": forma,
                "veces": veces,
                "en cuántas respuestas": respuestas_con[clave],
                "porcentaje de las palabras contadas": _normalizar(
                    100.0 * veces / palabras_totales
                ),
            }
        )
    resultado = _resultado_base(
        "tabla",
        f"palabras más repetidas de {columna.nombre} · "
        f"{len(conteo)} distintas en {usadas} respuestas",
    )
    resultado["tabla"] = _tabla_a_dict(
        Tabla(
            (
                Columna("palabra", "texto"),
                Columna("veces", "entero"),
                Columna("en cuántas respuestas", "entero"),
                Columna("porcentaje de las palabras contadas", "numero"),
            ),
            filas_tabla,
        )
    )
    resultado["cifra"] = {
        "palabras_contadas": palabras_totales,
        "palabras_distintas": len(conteo),
        "respuestas_con_texto": usadas,
        "palabras_vacias_quitadas": quitadas_vacias,
        "palabras_cortas_quitadas": quitadas_cortas,
    }
    if ordenadas:
        resultado["cifra"]["mas_repetida_veces"] = ordenadas[0][1]
    resultado["filas_entrada"] = len(tabla.filas)
    resultado["filas_salida"] = len(filas_tabla)
    resultado["filas_usadas"] = usadas
    resultado["ausentes"] = ausentes
    avisos = []
    if ausentes:
        avisos.append(
            f"Se han contado {usadas} de {len(tabla.filas)} filas: "
            f"{ausentes} tienen «{columna.nombre}» vacío y quedan fuera, contadas."
        )
    if len(conteo) > top_n:
        avisos.append(
            f"Se enseñan las {top_n} más repetidas de {len(conteo)} "
            "palabras distintas; sube «Cuántas palabras enseñar» para ver más."
        )
    resultado["avisos"] = avisos
    resultado["supuestos"] = [
        f"Filas que llegan: {len(tabla.filas)}; respuestas con texto: "
        f"{usadas}; vacías fuera: {ausentes}. Palabras contadas: "
        f"{palabras_totales}; vacías quitadas: {quitadas_vacias}; "
        f"cortas (menos de {minimo_letras} letras) quitadas: {quitadas_cortas}.",
        "Se cuenta sin mayúsculas ni acentos (la ñ se respeta) y se "
        "enseña la escritura más frecuente. No lematiza: «corre» y "
        "«corriendo» son palabras distintas. No entiende negaciones: "
        "«no me gusta» cuenta «gusta» igual que «me gusta».",
        (
            f"Palabras vacías quitadas: la lista visible de la pieza ({len(vacias)} palabras)."
            if quitar_vacias
            else "No se quitan palabras vacías: «de», «la» y «que» salen contadas como las demás."
        ),
    ]
    return resultado


def _ejecutar_roc(pieza: PiezaBanco, entradas: list[dict], contexto: dict) -> dict:
    """«Curva ROC y AUC», híbrida como correlación.

    Curva, AUC (por rangos, empates promediados), tabla de umbrales
    con sensibilidad/especificidad/VPP/VPN y umbral elegido se
    calculan en la pieza, también sin R. El intervalo de confianza
    del AUC (DeLong) lo da R con el código generado de la pieza;
    sin R queda en espera en ámbar, enviable sin intervalo inventado.
    """
    tabla = _entrada_tabla(entradas, pieza)
    parametros = pieza.parametros
    columna_realidad = _columna_o_error(tabla, str(parametros.get("columna_realidad") or ""), pieza)
    columna_puntuacion = _columna_o_error(
        tabla, str(parametros.get("columna_puntuacion") or ""), pieza
    )
    valor_si = str(parametros.get("valor_si") or "").strip()
    direccion = str(parametros.get("direccion") or "mayor_es_si")
    signo = 1.0 if direccion == "mayor_es_si" else -1.0
    nivel = _decimal_param(parametros, "nivel_confianza", 0.95)
    _numeros_de(tabla, columna_puntuacion)
    registro: dict = {}
    casos: list[tuple[bool, float]] = []
    etiquetas: dict[str, int] = {}
    ausentes = 0
    for fila in tabla.filas:
        realidad = fila.get(columna_realidad.nombre)
        puntuacion = fila.get(columna_puntuacion.nombre)
        if es_vacio(realidad) or es_vacio(puntuacion):
            ausentes += 1
            continue
        etiqueta = etiqueta_canonica(realidad, columna_realidad.tipo, registro)
        etiquetas[etiqueta] = etiquetas.get(etiqueta, 0) + 1
        casos.append((etiqueta, signo * _numero_de(puntuacion, columna_puntuacion)))
    if len(etiquetas) > 2:
        raise ErrorPiezaBanco(
            "La realidad tiene que tener dos valores y en «"
            + columna_realidad.nombre
            + f"» hay {len(etiquetas)} ({', '.join('«' + e + '»' for e in list(etiquetas)[:6])}). "
            "Agrupa o filtra antes a los dos que quieres separar."
        )
    if valor_si not in etiquetas:
        raise ErrorPiezaBanco(
            f"El valor «{valor_si}» no sale en «{columna_realidad.nombre}»"
            + (f" (salen: {', '.join('«' + e + '»' for e in etiquetas)}). " if etiquetas else ". ")
            + "Escríbelo tal cual sale en la columna."
        )
    positivos = [p for etiqueta, p in casos if etiqueta == valor_si]
    negativos = [p for etiqueta, p in casos if etiqueta != valor_si]
    n_si, n_no = len(positivos), len(negativos)
    if not n_si or not n_no:
        raise ErrorPiezaBanco(
            "No hay curva que dibujar: hacen falta casos de «sí» y de "
            f"«no» con puntuación, y hay {n_si} de «sí» y {n_no} de «no» "
            f"({ausentes} filas fuera por valor vacío)."
        )
    # AUC por rangos (Mann-Whitney): empates promediados, como R.
    rangos = _rangos([p for _, p in casos])
    suma_rangos_si = math.fsum(
        rango for (etiqueta, _), rango in zip(casos, rangos, strict=True) if etiqueta == valor_si
    )
    auc = (suma_rangos_si - n_si * (n_si + 1) / 2) / (n_si * n_no)
    # Tabla de umbrales: cada puntuación distinta como corte (>= = «sí»
    # en la dirección elegida; el umbral se enseña en la puntuación
    # original, sin el signo de la inversión).
    umbrales = sorted({p for _, p in casos}, reverse=True)
    filas_tabla = []
    puntos_curva = [{"x": 0, "y": 0}]
    mejor_youden: tuple[float, float, float] | None = None
    for umbral in umbrales:
        vp = sum(1 for p in positivos if p >= umbral)
        fp = sum(1 for p in negativos if p >= umbral)
        fn, vn = n_si - vp, n_no - fp
        sensibilidad = vp / n_si
        especificidad = vn / n_no
        youden = sensibilidad + especificidad - 1
        filas_tabla.append(
            {
                "umbral": _normalizar(signo * umbral),
                "verdaderos positivos": vp,
                "falsos positivos": fp,
                "verdaderos negativos": vn,
                "falsos negativos": fn,
                "sensibilidad": _normalizar(sensibilidad),
                "especificidad": _normalizar(especificidad),
                "valor predictivo positivo": (_normalizar(vp / (vp + fp)) if vp + fp else None),
                "valor predictivo negativo": (_normalizar(vn / (vn + fn)) if vn + fn else None),
                "índice de Youden": _normalizar(youden),
            }
        )
        puntos_curva.append(
            {
                "x": _normalizar(1 - especificidad),
                "y": _normalizar(sensibilidad),
                "umbral": _normalizar(signo * umbral),
            }
        )
        clave_youden = (youden, especificidad, umbral)
        if mejor_youden is None or clave_youden > mejor_youden:
            mejor_youden = clave_youden
    if puntos_curva[-1] != {"x": 1, "y": 1} and (
        puntos_curva[-1]["x"] != 1 or puntos_curva[-1]["y"] != 1
    ):
        puntos_curva.append({"x": 1, "y": 1})
    umbral_texto = str(parametros.get("umbral") or "").strip()
    if umbral_texto:
        try:
            umbral_elegido = signo * float(umbral_texto.replace(",", "."))
        except ValueError:
            raise ErrorPiezaBanco(
                "El umbral debe ser un número de la puntuación, o "
                "déjalo vacío y se sugiere el de Youden."
            ) from None
        origen_umbral = "el que pusiste"
    else:
        assert mejor_youden is not None
        umbral_elegido = mejor_youden[2]
        origen_umbral = "sugerencia de Youden"
    vp = sum(1 for p in positivos if p >= umbral_elegido)
    fp = sum(1 for p in negativos if p >= umbral_elegido)
    fn, vn = n_si - vp, n_no - fp
    cifra: dict[str, Any] = {
        "auc": _normalizar(auc),
        "casos_si": n_si,
        "casos_no": n_no,
        "umbral": _normalizar(signo * umbral_elegido),
        "sensibilidad": _normalizar(vp / n_si),
        "especificidad": _normalizar(vn / n_no),
        "valor_predictivo_positivo": _normalizar(vp / (vp + fp)) if vp + fp else None,
        "valor_predictivo_negativo": _normalizar(vn / (vn + fn)) if vn + fn else None,
        "indice_youden": _normalizar(vp / n_si + vn / n_no - 1),
    }
    avisos: list[str] = []
    if ausentes:
        avisos.append(
            f"La curva usa {len(casos)} de {len(tabla.filas)} filas: "
            f"{ausentes} quedan fuera por realidad o puntuación vacía, contadas."
        )
    if min(n_si, n_no) < 10:
        avisos.append(
            f"Ojo: solo hay {n_si} casos de «sí» y {n_no} de «no»; el "
            "AUC y su intervalo son muy anchos con tan pocos casos."
        )
    if str(parametros.get("mismos_datos") or "no") == "si":
        avisos.append(
            "La puntuación viene de un modelo ajustado con estos "
            "mismos datos: el AUC sale optimista, porque el modelo ya "
            "vio estas filas. Mídelo en filas que el modelo no haya visto."
        )
    if auc < 0.5:
        avisos.append(
            "El AUC queda por debajo de 0,5: la puntuación separa al "
            "revés de la dirección elegida. Revisa si menor puntuación "
            "apunta al «sí»."
        )
    lectura = (
        "azar (no separa)"
        if abs(auc - 0.5) < 0.05
        else "débil"
        if auc < 0.7
        else "aceptable"
        if auc < 0.8
        else "buena"
        if auc < 0.9
        else "excelente en estas filas"
    )
    supuestos = [
        f"Filas que llegan: {len(tabla.filas)}; usadas: {len(casos)} "
        f"({n_si} de «sí» y {n_no} de «no»); fuera por valor vacío: {ausentes}.",
        f"AUC = {formatear_numero_es(_normalizar(auc))}: si coges un "
        "caso de «sí» y uno de «no» al azar, la puntuación ordena "
        f"bien el {formatear_numero_es(_normalizar(100 * auc))} % de "
        f"las parejas (lectura orientativa: {lectura}). 0,5 es azar "
        "y 1 es separación perfecta en estas filas.",
        f"Umbral {formatear_numero_es(cifra['umbral'])} ({origen_umbral}): "
        f"sensibilidad {formatear_numero_es(cifra['sensibilidad'])} "
        f"({vp} de {n_si} «sí» detectados) y especificidad "
        f"{formatear_numero_es(cifra['especificidad'])} ({vn} de {n_no} "
        "«no» bien descartados). Youden equilibra las dos; el coste "
        "de cada error lo pones tú, no la curva.",
    ]

    def parcial(sin_contraste_r: bool) -> dict:
        resultado = _resultado_base(
            "grafico",
            f"curva ROC de {columna_puntuacion.nombre} · AUC "
            f"{formatear_numero_es(_normalizar(auc))}",
        )
        resultado["tabla"] = _tabla_a_dict(
            Tabla(
                (
                    Columna("umbral", "numero"),
                    Columna("verdaderos positivos", "entero"),
                    Columna("falsos positivos", "entero"),
                    Columna("verdaderos negativos", "entero"),
                    Columna("falsos negativos", "entero"),
                    Columna("sensibilidad", "numero"),
                    Columna("especificidad", "numero"),
                    Columna("valor predictivo positivo", "numero"),
                    Columna("valor predictivo negativo", "numero"),
                    Columna("índice de Youden", "numero"),
                ),
                filas_tabla,
            )
        )
        resultado["cifra"] = cifra
        resultado["grafico"] = {
            "tipo": "curva_roc",
            "columna_x": "1 − especificidad",
            "columna_y": "sensibilidad",
            "puntos": puntos_curva,
            "diagonal_azar": True,
            "auc": _normalizar(auc),
            "umbral": cifra["umbral"],
        }
        resultado["avisos"] = avisos
        resultado["supuestos"] = supuestos
        resultado["filas_entrada"] = len(tabla.filas)
        resultado["filas_salida"] = len(filas_tabla)
        resultado["filas_usadas"] = len(casos)
        resultado["ausentes"] = ausentes
        resultado["sin_contraste_r"] = sin_contraste_r
        resultado["espera_r"] = sin_contraste_r
        resultado["semilla"] = semilla_de(pieza)
        return resultado

    motor_r = contexto.get("motor_r")
    ejecutar = getattr(motor_r, "ejecutar_codigo_banco", None)
    if ejecutar is None:
        raise _espera_r(
            parcial(sin_contraste_r=True),
            "Sin intervalo: falta R (R no encontrado en este equipo); "
            "la curva, el AUC y la tabla de umbrales ya están y el "
            "resto funciona perfecto sin R. Descarga la última versión "
            "de R desde el enlace oficial de CRAN de este aviso, "
            "instálala y pulsa «Comprobar R».",
        )
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    try:
        salida = ejecutar(tabla, codigo_r_generado(pieza, tipos=tipos), semilla_de(pieza))
    except ValueError as error:
        mensaje = str(error)
        if "Se enseñan" not in mensaje:
            mensaje += (
                " Se enseñan la curva, el AUC y la tabla de umbrales ya "
                "calculados; el resto del banco sigue igual."
            )
        raise ErrorPiezaBanco(mensaje, datos=parcial(sin_contraste_r=True)) from None
    cifra_r = salida.get("cifra") or {}
    if "ic_min" in cifra_r and "ic_max" in cifra_r:
        cifra["ic_min"] = _normalizar(float(cifra_r["ic_min"]))
        cifra["ic_max"] = _normalizar(float(cifra_r["ic_max"]))
        supuestos.append(
            f"Intervalo de confianza del {formatear_numero_es(_normalizar(100 * nivel))} % "
            f"para el AUC (DeLong, calculado por R): de "
            f"{formatear_numero_es(cifra['ic_min'])} a "
            f"{formatear_numero_es(cifra['ic_max'])}. Si incluye el "
            "0,5, los datos también encajan con que la puntuación no separe."
        )
        if "auc" in cifra_r and abs(float(cifra_r["auc"]) - auc) > 1e-6:
            avisos.append(
                "Ojo: el AUC que devuelve R ("
                + formatear_numero_es(_normalizar(float(cifra_r["auc"])))
                + ") no coincide con el de la pieza; revisa la columna "
                "de realidad y el valor «sí»."
            )
    else:
        avisos.append(
            "R no ha devuelto el intervalo del AUC; se enseñan la "
            "curva y el AUC sin intervalo inventado."
        )
    return parcial(sin_contraste_r=False)


def _ejecutar_texto(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    parametros = pieza.parametros
    plantilla = str(parametros.get("plantilla") or "")
    huecos = parametros.get("huecos") or []
    cifras: dict[str, dict] = {}
    for entrada in entradas:
        resultado = entrada.get("resultado") or {}
        if isinstance(resultado.get("cifra"), dict):
            cifras[entrada["origen_id"]] = resultado["cifra"]
    valores: dict[str, str] = {}
    for hueco in huecos:
        if not isinstance(hueco, dict):
            continue
        nombre = str(hueco.get("nombre") or "").strip()
        campo = str(hueco.get("campo") or "").strip()
        origen_id = str(hueco.get("origen_id") or "")
        if not nombre or not campo:
            continue
        cifra = cifras.get(origen_id)
        if cifra is None or cifra.get(campo) is None:
            raise ErrorPiezaBanco(
                f"El hueco {{{nombre}}} espera la cifra «{campo}» de la pieza "
                "conectada y todavía no está calculada o no se puede calcular "
                "con estos datos. Revisa esa pieza; el texto no se rellena "
                "con un número inventado."
            )
        # Un hueco con un valor p se rellena con el mismo formato
        # honesto: nunca «0» a secas.
        valores[nombre] = (
            formatear_p(cifra[campo])
            if campo.startswith("p_valor") or campo.startswith("shapiro")
            else formatear_numero_es(cifra[campo])
        )
    faltan = [nombre for nombre in _PATRON_HUECO.findall(plantilla) if nombre not in valores]
    if faltan:
        lista = ", ".join("{" + nombre + "}" for nombre in faltan)
        raise ErrorPiezaBanco(
            f"En el texto quedan huecos sin cifra asignada: {lista}. Di qué cifra va en cada hueco."
        )
    texto = _PATRON_HUECO.sub(lambda coincidencia: valores[coincidencia.group(1)], plantilla)
    resultado = _resultado_base("texto", texto[:80])
    resultado["texto"] = texto
    resultado["filas_entrada"] = len(entradas)
    resultado["filas_salida"] = 1
    resultado["filas_usadas"] = len(valores)
    return resultado


def _ejecutar_salida_dashboard(pieza: PiezaBanco, entradas: list[dict]) -> dict:
    """Recoge lo conectado tal cual, sin recalcular ni añadir filas.

    Cada cable de entrada es una sección del envío: su tabla exacta,
    su gráfico entero, su texto o su cifra, como ya los calculó la
    pieza de origen. La pieza no produce tabla propia: manda.
    """
    secciones = []
    for entrada in entradas:
        resultado = entrada.get("resultado") or {}
        puerto = entrada["cable"].puerto_destino
        seccion = {"origen_id": entrada["origen_id"], "puerto": puerto}
        if puerto == "tabla":
            tabla = tabla_de_entrada(entrada)
            if tabla is None:
                raise ErrorPiezaBanco(
                    f"A «{pieza.nombre}» le llega un cable de tabla sin "
                    "tabla calculada. Revisa la pieza anterior: puede "
                    "estar sin configurar o desactualizada."
                )
            seccion["tabla"] = _tabla_a_dict(tabla)
        elif puerto == "grafico":
            grafico = resultado.get("grafico")
            if not isinstance(grafico, dict) or not grafico.get("puntos"):
                raise ErrorPiezaBanco(
                    f"A «{pieza.nombre}» le llega un gráfico sin puntos "
                    "que dibujar. Revisa la pieza del gráfico antes de "
                    "mandarlo al Dashboard."
                )
            seccion["grafico"] = grafico
            if isinstance(resultado.get("tabla"), dict):
                seccion["tabla"] = resultado["tabla"]
        elif puerto == "texto":
            texto = str(resultado.get("texto") or "").strip()
            if not texto:
                raise ErrorPiezaBanco(
                    f"A «{pieza.nombre}» le llega un texto vacío. "
                    "Escribe el texto y sus huecos antes de mandarlo."
                )
            seccion["texto"] = resultado["texto"]
        else:
            cifra = resultado.get("cifra")
            if not isinstance(cifra, dict) or not cifra:
                raise ErrorPiezaBanco(
                    f"A «{pieza.nombre}» le llega un cable de cifra sin "
                    "cifra calculada. Revisa la pieza anterior."
                )
            seccion["cifra"] = cifra
        secciones.append(seccion)
    if not secciones:
        raise ErrorPiezaBanco(
            "Conecta a esta pieza lo que quieras mandar al Dashboard: "
            "un informe, un gráfico o una tabla, cada uno con su cable."
        )
    # Resultados distintos por pieza de origen, no cables: la misma
    # pieza por dos puertos es un resultado listo y una casilla en
    # la hoja, así la cuenta de la tarjeta y la hoja cuadran.
    cuantas = len({seccion["origen_id"] for seccion in secciones})
    resultado = _resultado_base(
        "salida_dashboard",
        f"{cuantas} {'resultado listo' if cuantas == 1 else 'resultados listos'} "
        "para el Dashboard",
    )
    resultado["secciones"] = secciones
    for seccion in secciones:
        if resultado["tabla"] is None and seccion.get("tabla"):
            resultado["tabla"] = seccion["tabla"]
        if resultado["grafico"] is None and seccion.get("grafico"):
            resultado["grafico"] = seccion["grafico"]
        if resultado["texto"] is None and seccion.get("texto"):
            resultado["texto"] = seccion["texto"]
        if resultado["cifra"] is None and seccion.get("cifra"):
            resultado["cifra"] = seccion["cifra"]
    filas = sum(
        len((seccion.get("tabla") or {}).get("filas") or [])
        for seccion in secciones
    )
    resultado["filas_entrada"] = filas
    resultado["filas_salida"] = filas
    resultado["filas_usadas"] = filas
    return resultado
