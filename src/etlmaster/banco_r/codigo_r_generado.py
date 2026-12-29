"""Código R generado desde la configuración de cada pieza."""

import math
import re

from etlmaster.dominio.piezas_trasladadas import TRASLADADAS_A_R
from etlmaster.dashboard.informes import NOMBRES_MEDIDA, nombre_columna_medida
from etlmaster.dominio.piezas_banco import PiezaBanco
from etlmaster.dominio.tipos import (
    interpretar_fecha,
    interpretar_momento,
    interpretar_numero,
    minutos_desde_texto,
)

from .catalogo_base import (
    _PATRON_HUECO,
    _POR_ID,
    PALABRAS_VACIAS_ES,
    TIPOS_CODIGO_R_EDITABLE,
    TIPOS_ESTADISTICOS,
    TIPOS_GRAFICO_CON_GRUPO,
    TIPOS_RESUMIR_DETECTAR,
    VERSION_PLANTILLAS_R,
    _clave_palabra,
    _decimal_param,
    _r_texto,
)
from .codigo_r_canonico import _R_CANONICO, _codigo_r_resumir_detectar, _valor_grupo_r
from .grafo import (
    campo_base_agrupar,
    campo_medida_agrupar,
    campos_agrupar,
    columnas_predictoras,
    entero_param,
    medida_agrupar,
    semilla_de,
)
from .piezas_generadores_r import codigo_r_estadistico


def codigo_r_generado(pieza: PiezaBanco, nombre_salida: str = "", tipos: dict | None = None) -> str:
    """Código R generado desde la configuración de la pieza.

    R es el lenguaje del banco: este código es el de la pieza, para
    verlo, tocarlo (donde aplica) y seguir en RStudio. Contrato de
    las piezas editables: entra una tabla en ``datos`` y sale
    ``resultado`` (un data.frame, un vector numérico con nombres o
    ``list(tabla = ..., cifra = ...)``), sin archivos, red ni sistema.

    Agrupar y comparar va según el tipo de la columna, como la pieza:
    la misma fecha en dos formatos o el mismo número escrito de otra
    manera es un solo grupo, y fecha_hora se compara por instante con
    su zona. Si el tipo no se conoce (``tipos`` sin esa columna), el
    código lleva «auto» y R solo funde lo que la forma declara sin
    ambigüedad (fechas, instantes, porcentajes, duraciones y números
    con marca decimal o de moneda); los códigos «001»/«1» no se
    funden ni en auto ni en texto.

    Args:
        pieza: pieza cuyo código se genera.
        nombre_salida: nombre visible de la salida elegida, si aplica.
        tipos: tipos de columna de la tabla que llega, si se conocen.

    Returns:
        Guion R comentado en llano.
    """
    parametros = pieza.parametros
    tipos = tipos or {}

    def tipo_de(nombre: str) -> str:
        return str(tipos.get(nombre) or "auto")

    if pieza.tipo in TIPOS_ESTADISTICOS:
        try:
            return codigo_r_estadistico(pieza.tipo, parametros, semilla_de(pieza))
        except ValueError:
            return codigo_r_estadistico(pieza.tipo, {}, semilla_de(pieza))
    editable = pieza.tipo in TIPOS_CODIGO_R_EDITABLE
    propio = pieza.tipo == "mi_codigo_r"
    cabecera = (
        f"# ETLMaster · banco de construcción · "
        f"{'plantilla de tu código' if propio else 'código generado'} "
        f"v{VERSION_PLANTILLAS_R}\n"
        f"# Pieza: {pieza.nombre} ({_POR_ID[pieza.tipo]['titulo']})\n"
        "# R base, sin paquetes nuevos. R es el lenguaje del banco: "
        "este código es el de la pieza.\n"
        + (
            (
                "# Paso avanzado: es tu código. Entra una tabla en «datos» y debe salir "
                if propio
                else "# Puedes tocarlo: entra una tabla en «datos» y debe salir "
            )
            + "«resultado»\n# (data.frame, vector numérico con nombres o "
            "list(tabla = ..., cifra = ...)).\n"
            "# Sin archivos, red ni sistema; solo se ejecuta cuando pulsas ejecutar.\n"
            f"set.seed({semilla_de(pieza)})  # semilla visible: lo aleatorio se repite igual\n"
            if editable
            else "# «datos» es la tabla que llega a la pieza.\n"
        )
    )
    if pieza.tipo in TIPOS_RESUMIR_DETECTAR:
        cuerpo = _codigo_r_resumir_detectar(pieza)
    elif pieza.tipo in TRASLADADAS_A_R:
        # Pieza trasladada sin código propio declarado: no se inventa
        # un script que no calcule lo mismo.
        cuerpo = (
            "# Esta pieza calcula igual que siempre, con las mismas\n"
            "# cifras; su código R propio está en la pieza.\n"
            "resultado <- datos\n"
        )
    elif pieza.tipo == "elegir_tabla":
        nombre = nombre_salida or "tu salida"
        cuerpo = (
            f"# Tabla de partida: la salida «{nombre}» ya ejecutada.\n"
            "# Exporta esa salida a CSV y cárgala así:\n"
            f"datos <- read.csv({_r_texto(nombre + '.csv')}, stringsAsFactors = FALSE, "
            'check.names = FALSE, colClasses = "character", encoding = "UTF-8", '
            "blank.lines.skip = FALSE)  # filas vacías de 1 columna no se saltan\n"
            "resultado <- datos\n"
        )
    elif pieza.tipo == "mi_codigo_r":
        cuerpo = (
            "# Paso avanzado: escribe aquí tu código R desde cero.\n"
            "# Contrato: entra una tabla en «datos» y debe salir\n"
            "# «resultado»: un data.frame, un vector numérico con\n"
            "# nombres o list(tabla = ..., cifra = ...).\n"
            "# Sin archivos, red ni sistema; solo R base (stats:: y\n"
            "# graphics::). Solo se ejecuta cuando pulsas ejecutar.\n"
            "# Ejemplo: media de una columna por grupo.\n"
            '#   resultado <- aggregate(datos[["importe"]],\n'
            '#     by = list(datos[["canal"]]), FUN = mean)\n'
            "# Tal cual está, la pieza devuelve la tabla sin tocar:\n"
            "resultado <- datos\n"
        )
    elif pieza.tipo == "filtrar":
        columna = str(parametros.get("columna") or "columna")
        operador = str(parametros.get("operador") or "igual")
        valor = str(parametros.get("valor") or "")
        simbolo = {
            "igual": "==",
            "distinto": "!=",
            "mayor": ">",
            "mayor_igual": ">=",
            "menor": "<",
            "menor_igual": "<=",
        }.get(operador)
        referencia = f"datos[[{_r_texto(columna)}]]"
        cuerpo_canonico = False
        tipo_columna = tipo_de(columna)
        if operador == "vacio":
            condicion = f'is.na({referencia}) | {referencia} == ""'
        elif operador == "no_vacio":
            condicion = f'!is.na({referencia}) & {referencia} != ""'
        elif operador == "contiene":
            # fixed=TRUE ignora ignore.case en R: minúsculas en ambos
            # lados, como el casefold de la pieza.
            condicion = (
                f"grepl(tolower({_r_texto(valor)}), "
                f"tolower(as.character({referencia})), fixed = TRUE)"
            )
        else:
            # Tipo con el que comparar: el de la columna si se conoce;
            # si no, el que declara la forma del valor escrito (una
            # fecha_hora con zona se compara por instante, no como
            # texto ISO, que ordenaba «10:00+01:00» después de
            # «09:30Z» siendo antes).
            tipo_comparar = tipo_columna
            if tipo_comparar == "auto":
                limpio = valor.strip()
                if interpretar_momento(limpio) is not None and re.search(r"\d{1,2}:\d{2}", limpio):
                    tipo_comparar = "fecha_hora"
                elif interpretar_fecha(limpio) is not None:
                    tipo_comparar = "fecha"
                elif limpio.endswith("%") and interpretar_numero(limpio[:-1]) is not None:
                    tipo_comparar = "porcentaje"
                elif re.fullmatch(r"[+-]?\d+:[0-5]\d(:[0-5]\d)?", limpio) or (
                    minutos_desde_texto(limpio) is not None
                    and re.search(r"\d\s*(h|min|s)\b", limpio)
                ):
                    tipo_comparar = "duracion"
            comparables = (
                "fecha",
                "fecha_hora",
                "hora",
                "entero",
                "numero",
                "porcentaje",
                "duracion",
            )
            numero = interpretar_numero(valor.strip())
            if tipo_comparar in comparables and operador not in ("igual", "distinto"):
                condicion = (
                    f".comparable({referencia}, {_r_texto(tipo_comparar)}) {simbolo} "
                    f".comparable({_r_texto(valor)}, {_r_texto(tipo_comparar)})"
                )
                cuerpo_canonico = True
            elif tipo_comparar not in ("auto", "texto") and operador in (
                "igual",
                "distinto",
            ):
                # Igualdad según el tipo, la misma que agrupa: fecha en
                # cualquier formato, instante con otra zona, correo
                # sin capitalización, sí/no con otra escritura.
                condicion = (
                    f".clave_canonica({referencia}, {_r_texto(tipo_comparar)}) {simbolo} "
                    f".clave_canonica({_r_texto(valor)}, {_r_texto(tipo_comparar)})"
                )
                cuerpo_canonico = True
            elif numero is not None and any(c in valor for c in ",€"):
                # Número escrito en español («1.234,56 €»): la columna
                # llega character y comparar como texto da 0 filas.
                # numero la entiende igual que la pieza.
                condicion = f".numero({referencia}) {simbolo} {numero!r}"
                cuerpo_canonico = True
            elif numero is not None:
                # Comparar un número con el texto «100» en R compara
                # como texto («9» > «100»): si la columna es numérica
                # se compara como número; si es texto (códigos «001»),
                # se sigue comparando como texto.
                condicion = (
                    f"if (is.numeric({referencia})) {referencia} {simbolo} {numero!r} "
                    f"else {referencia} {simbolo} {_r_texto(valor)}"
                )
            elif operador in ("igual", "distinto"):
                # La pieza compara texto sin mayúsculas (casefold).
                condicion = (
                    f"tolower(as.character({referencia})) {simbolo} tolower({_r_texto(valor)})"
                )
            else:
                condicion = f"{referencia} {simbolo} {_r_texto(valor)}"
        cuerpo = (
            (_R_CANONICO if cuerpo_canonico else "") + f"quedan <- {condicion}\n"
            "quedan[is.na(quedan)] <- FALSE  # los vacíos quedan fuera y se cuentan\n"
            "resultado <- datos[quedan, , drop = FALSE]\n"
        )
    elif pieza.tipo == "agrupar_resumir":
        campos = campos_agrupar(pieza) or ["grupo"]
        medida = medida_agrupar(pieza)
        campo = campo_medida_agrupar(pieza) or "valor"
        base = campo_base_agrupar(pieza) or "base"
        # El grupo vacío forma su grupo «sin valor», como en la pieza:
        # sin etiquetar, aggregate/table/split tiran los NA y ese
        # grupo desaparecía del código R.
        previo_grupos = _R_CANONICO + "".join(
            f"grupo_{indice} <- .etiqueta_canonica(datos[[{_r_texto(campo_grupo)}]], "
            f"{_r_texto(tipo_de(campo_grupo))})\n"
            for indice, campo_grupo in enumerate(campos, start=1)
        )
        if medida in (
            "sumar",
            "media",
            "mediana",
            "percentil_25",
            "percentil_75",
            "percentil_90",
            "porcentaje",
            "porcentaje_total",
            "media_ponderada",
        ):
            # La medida puede venir como texto español («1.234,56 €»):
            # la pieza lo entiende y el R debe dar la misma cifra.
            columnas_numero = [campo] + (
                [base] if medida in ("porcentaje", "media_ponderada") else []
            )
            previo_grupos += "".join(
                f"datos[[{_r_texto(nombre)}]] <- .numero_tipo("
                f"datos[[{_r_texto(nombre)}]], {_r_texto(tipo_de(nombre))})\n"
                for nombre in dict.fromkeys(columnas_numero)
            )
        grupo_r = "list(" + ", ".join(f"grupo_{i}" for i in range(1, len(campos) + 1)) + ")"
        if medida == "contar":
            cuerpo = (
                "# Contar filas por grupo. Con dos o más campos, table()\n"
                "# cruza todos los valores y crea combinaciones que no\n"
                "# existen en los datos con Freq = 0 (grupo fantasma):\n"
                "# fuera, como en la pieza, solo grupos observados.\n"
                + previo_grupos
                + f"resultado <- as.data.frame(table({grupo_r}))\n"
                "resultado <- resultado[resultado$Freq > 0, , drop = FALSE]\n"
                "rownames(resultado) <- NULL\n"
            )
        elif medida in ("porcentaje", "porcentaje_total", "media_ponderada"):
            # El denominador del porcentaje del total es el de TODA la
            # tabla: se calcula antes de partir por grupos (dentro del
            # grupo daría siempre 100) y sin comentarios en mitad de la
            # llamada, que rompían el sapply al ejecutar en R.
            campo_r = f"grupo[[{_r_texto(campo)}]]"
            base_r = f"grupo[[{_r_texto(base)}]]"
            previo = ""
            if medida == "porcentaje":
                lineas = (
                    f"    numerador <- sum({campo_r}, na.rm = TRUE)\n"
                    f"    denominador <- sum({base_r}, na.rm = TRUE)\n"
                    f"    if (!any(!is.na({campo_r})) || !any(!is.na({base_r})) || "
                    "denominador == 0) NA_real_ else 100 * numerador / denominador\n"
                )
            elif medida == "porcentaje_total":
                previo = (
                    f"total_tabla <- sum(datos[[{_r_texto(campo)}]], na.rm = TRUE)"
                    "  # denominador: total de toda la tabla\n"
                )
                lineas = (
                    f"    if (!any(!is.na({campo_r})) || total_tabla == 0) NA_real_ "
                    f"else 100 * sum({campo_r}, na.rm = TRUE) / total_tabla\n"
                )
            else:
                lineas = (
                    f"    quedan <- !is.na({campo_r}) & !is.na({base_r})\n"
                    f"    if (!any(quedan) || sum({base_r}[quedan]) == 0) NA_real_ "
                    f"else weighted.mean({campo_r}[quedan], {base_r}[quedan])\n"
                )
            columnas_grupo_r = ", ".join(
                f"grupo_{i} = vapply(por_grupo, function(grupo) "
                f"grupo[[{_r_texto(f'.grupo_{i}')}]][1], character(1))"
                for i in range(1, len(campos) + 1)
            )
            cuerpo = (
                f"# {NOMBRES_MEDIDA.get(medida, medida)} por grupo; los "
                "vacíos quedan fuera y se cuentan en la pieza.\n"
                + previo_grupos
                + previo
                + "".join(
                    f"datos[[{_r_texto(f'.grupo_{i}') }]] <- grupo_{i}\n"
                    for i in range(1, len(campos) + 1)
                )
                + "por_grupo <- split(datos, "
                + grupo_r
                # drop = TRUE: sin él, con dos campos split cruza los
                # valores y crea grupos fantasma sin filas (NA).
                + ", drop = TRUE)\n"
                "resultado <- data.frame(\n"
                "  valor = vapply(por_grupo, function(grupo) {\n"
                + lineas
                + "  }, numeric(1)), stringsAsFactors = FALSE)\n"
                f"resultado <- cbind(data.frame({columnas_grupo_r},\n"
                "  stringsAsFactors = FALSE), resultado)\n"
                "rownames(resultado) <- NULL\n"
            )
        else:
            # Cada función lleva sus vacíos dentro: pasar na.rm = TRUE
            # a una función propia sin ese argumento rompía en R
            # («unused argument») en distintos, primero, último y
            # percentiles. Sin valores el grupo queda NA, como en la
            # pieza, no un 0 o un infinito inventados.
            con_valores = 'function(x) { x <- x[!is.na(x) & x != ""]; '
            funcion = {
                "sumar": con_valores + "if (!length(x)) NA_real_ else sum(x) }",
                "media": con_valores + "if (!length(x)) NA_real_ else mean(x) }",
                "mediana": con_valores + "if (!length(x)) NA_real_ else median(x) }",
                "minimo": con_valores + "if (!length(x)) NA else min(x) }",
                "maximo": con_valores + "if (!length(x)) NA else max(x) }",
                "distintos": con_valores + "length(unique(x)) }",
                "primero": con_valores + "if (!length(x)) NA else x[1] }",
                "ultimo": con_valores + "if (!length(x)) NA else tail(x, 1) }",
                "percentil_25": con_valores
                + "if (!length(x)) NA_real_ else quantile(x, 0.25, names = FALSE) }",
                "percentil_75": con_valores
                + "if (!length(x)) NA_real_ else quantile(x, 0.75, names = FALSE) }",
                "percentil_90": con_valores
                + "if (!length(x)) NA_real_ else quantile(x, 0.90, names = FALSE) }",
            }.get(medida, con_valores + "if (!length(x)) NA_real_ else mean(x) }")
            cuerpo = (
                f"# {NOMBRES_MEDIDA.get(medida, medida)} por grupo; los "
                "vacíos quedan fuera y se cuentan en la pieza.\n"
                + previo_grupos
                + f"resultado <- aggregate(datos[[{_r_texto(campo)}]],\n"
                f"  by = {grupo_r},\n"
                f"  FUN = {funcion})\n"
            )
        # Cabeceras de la pieza, no las crudas de R (Group.1/x,
        # Var1/Freq): tocar el código no cambia la tabla canal/
        # importe. El grupo vacío vuelve a hueco (se ve «—») y el
        # «sin valor» escrito en los datos, a su texto.
        try:
            nombre_medida_r = nombre_columna_medida(
                medida,
                None if medida == "contar" else campo,
                base if medida in ("porcentaje", "media_ponderada") else None,
            )
        except ValueError:
            nombre_medida_r = "valor"
        nombres_r = ", ".join(
            _r_texto(nombre) for nombre in campos + [nombre_medida_r]
        )
        campos_r = ", ".join(_r_texto(nombre) for nombre in campos)
        cuerpo += (
            "# Columnas con su nombre de la pieza, no los crudos de R.\n"
            f"names(resultado) <- c({nombres_r})\n"
            f"for (columna_grupo in c({campos_r})) {{\n"
            "  valores_grupo <- as.character(resultado[[columna_grupo]])\n"
            '  valores_grupo[valores_grupo == "sin valor"] <- NA\n'
            '  valores_grupo <- sub(" \\\\(escrito así en los datos\\\\)$",'
            ' "", valores_grupo)\n'
            "  resultado[[columna_grupo]] <- valores_grupo\n"
            "}\n"
        )
    elif pieza.tipo == "comparar_grupos":
        grupo = str(parametros.get("columna_grupo") or "grupo")
        valor = str(parametros.get("columna_valor") or "valor")
        grupo_a = str(parametros.get("grupo_a") or "grupo A")
        grupo_b = str(parametros.get("grupo_b") or "grupo B")
        cuerpo = (
            _R_CANONICO + f"valores <- .numero_tipo(datos[[{_r_texto(valor)}]], "
            f"{_r_texto(tipo_de(valor))})\n"
            + f"claves <- .clave_canonica(datos[[{_r_texto(grupo)}]], "
            f"{_r_texto(tipo_de(grupo))})\n" + f"a <- valores[!is.na(claves) & claves == "
            f".clave_canonica({_r_texto(_valor_grupo_r(grupo_a))}, "
            f"{_r_texto(tipo_de(grupo))})]\n"
            f"b <- valores[!is.na(claves) & claves == "
            f".clave_canonica({_r_texto(_valor_grupo_r(grupo_b))}, "
            f"{_r_texto(tipo_de(grupo))})]\n"
            "a <- a[!is.na(a)]; b <- b[!is.na(b)]  # ausentes fuera, contados\n"
            # Grupo pequeño o constante: error en llano, no el de R en
            # inglés («not enough observations», «essentially constant»).
            "if (length(a) < 2 || length(b) < 2) {\n"
            '  stop(paste0("No se puede contrastar: un grupo tiene menos de ",\n'
            '              "2 filas usadas (", length(a), " y ", length(b),\n'
            '              "). Añade filas o elige otros grupos."))\n'
            "}\n"
            "if (length(unique(a)) < 2 && length(unique(b)) < 2) {\n"
            '  stop(paste0("No se puede contrastar: en los dos grupos todos ",\n'
            '              "los valores son iguales, así que no hay variación ",\n'
            '              "que comparar."))\n'
            "}\n"
            "# Supuestos: tamaños, medias, medianas y forma de cada grupo.\n"
            "c(filas_a = length(a), filas_b = length(b),\n"
            "  media_a = mean(a), media_b = mean(b),\n"
            "  mediana_a = median(a), mediana_b = median(b))\n"
            # Shapiro solo con 3..5000 valores y variación: con un grupo\n"
            # de 2 o constante explotaba y tumbaba todo el resultado.\n"
            "shapiro_o_na <- function(x) {\n"
            "  if (length(x) < 3 || length(x) > 5000 ||\n"
            "      length(unique(x)) < 2) return(NA)\n"
            "  shapiro.test(x)$p.value\n"
            "}\n"
            "c(shapiro_a = shapiro_o_na(a), shapiro_b = shapiro_o_na(b))\n"
            "# Contraste principal (Welch, no exige varianzas iguales) y\n"
            "# alternativa sin suponer campana. El valor p no es un veredicto.\n"
            "contraste <- t.test(b, a, var.equal = FALSE)\n"
            "mann <- suppressWarnings(wilcox.test(b, a))  # empates: p aproximado\n"
            "# Tamaño del efecto: d de Cohen y g de Hedges.\n"
            "combinada <- sqrt(((length(a) - 1) * var(a) +\n"
            "  (length(b) - 1) * var(b)) / (length(a) + length(b) - 2))\n"
            "efecto_d <- (mean(b) - mean(a)) / combinada\n"
            "resultado <- list(\n"
            f"  tabla = data.frame(grupo = c({_r_texto(grupo_a)}, {_r_texto(grupo_b)}),\n"
            "    media = c(mean(a), mean(b)), mediana = c(median(a), median(b)),\n"
            "    desviacion = c(sd(a), sd(b)), filas = c(length(a), length(b))),\n"
            "  cifra = c(diferencia = mean(b) - mean(a),\n"
            "    p_valor = contraste$p.value,\n"
            "    p_valor_mann_whitney = mann$p.value,\n"
            "    tamano_efecto_d = efecto_d))\n"
        )
    elif pieza.tipo == "descriptivos":
        valor = str(parametros.get("columna_valor") or "valor")
        grupo = str(parametros.get("columna_grupo") or "").strip()
        if grupo:
            cuerpo = (
                _R_CANONICO + f"valores <- .numero_tipo(datos[[{_r_texto(valor)}]], "
                f"{_r_texto(tipo_de(valor))})\n"
                + f"grupos <- .etiqueta_canonica(datos[[{_r_texto(grupo)}]], "
                f"{_r_texto(tipo_de(grupo))})\n"
            )
        else:
            cuerpo = (
                _R_CANONICO + f"valores <- .numero_tipo(datos[[{_r_texto(valor)}]], "
                f"{_r_texto(tipo_de(valor))})\n"
                'grupos <- rep("todas las filas", length(valores))\n'
            )
        cuerpo += (
            "# Descriptivos por grupo; los ausentes se cuentan, no se tiran\n"
            "# en silencio, y los atípicos se cuentan, no se quitan.\n"
            "describir <- function(x) {\n"
            "  ausentes <- sum(is.na(x)); x <- x[!is.na(x)]\n"
            "  if (!length(x)) return(data.frame(filas_usadas = 0,\n"
            "    ausentes = ausentes, media = NA, mediana = NA,\n"
            "    desviacion = NA, minimo = NA, cuartil_1 = NA,\n"
            "    cuartil_3 = NA, maximo = NA, rango_intercuartilico = NA,\n"
            "    atipicos = 0))\n"
            "  cuartiles <- quantile(x, probs = c(0.25, 0.75), names = FALSE)\n"
            "  iqr <- cuartiles[2] - cuartiles[1]\n"
            "  data.frame(filas_usadas = length(x), ausentes = ausentes,\n"
            "    media = mean(x), mediana = median(x), desviacion = sd(x),\n"
            "    minimo = min(x), cuartil_1 = cuartiles[1], cuartil_3 = cuartiles[2],\n"
            "    maximo = max(x), rango_intercuartilico = iqr,\n"
            "    atipicos = sum(x < cuartiles[1] - 1.5 * iqr |\n"
            "                   x > cuartiles[2] + 1.5 * iqr))\n"
            "}\n"
            # Sin do.call ni variable «q»: el código generado debe poder
            # tocarse y ejecutarse tal cual por el control de seguridad.
            "partes <- lapply(split(valores, grupos), describir)\n"
            "resultado <- Reduce(rbind, partes)\n"
            "rownames(resultado) <- names(partes)\n"
            "resultado <- cbind(grupo = rownames(resultado), resultado)\n"
            "rownames(resultado) <- NULL\n"
        )
    elif pieza.tipo == "frecuencias":
        columna = str(parametros.get("columna") or "columna")
        cuerpo = (
            _R_CANONICO
            + f"valores <- as.character(datos[[{_r_texto(columna)}]])\n"
            + 'ausentes <- sum(is.na(valores) | trimws(valores) == "")\n'
            + 'con_valor <- valores[!is.na(valores) & trimws(valores) != ""]\n'
            + "if (!length(con_valor)) stop("
            + _r_texto(
                f"«{columna}» está vacía en todas las filas que llegan, "
                "así que no hay frecuencias que contar."
            )
            + ")\n"
            # La categoría escrita «sin valor» se distingue del hueco;
            # los ausentes salen en su fila, como en la pieza.
            + f"con_valor <- .etiqueta_canonica(con_valor, {_r_texto(tipo_de(columna))})\n"
            + "# «porcentaje» reparte solo las filas con valor; el del total\n"
            + "# incluye los ausentes, que salen contados como «sin valor».\n"
            + "conteos <- sort(table(con_valor), decreasing = TRUE)\n"
            + "resultado <- data.frame(valor = names(conteos),\n"
            + "  filas = as.integer(conteos),\n"
            + "  porcentaje = 100 * as.numeric(conteos) / length(con_valor),\n"
            + "  porcentaje_del_total = 100 * as.numeric(conteos) / length(valores),\n"
            + "  porcentaje_acumulado = cumsum(100 * as.numeric(conteos) / length(con_valor)),\n"
            + "  stringsAsFactors = FALSE)\n"
            + "if (ausentes > 0) resultado <- rbind(resultado, data.frame(\n"
            + '  valor = "sin valor", filas = ausentes, porcentaje = NA_real_,\n'
            + "  porcentaje_del_total = 100 * ausentes / length(valores),\n"
            + "  porcentaje_acumulado = NA_real_, stringsAsFactors = FALSE))\n"
        )
    elif pieza.tipo == "contingencia":
        filas_c = str(parametros.get("columna_filas") or "filas")
        columnas_c = str(parametros.get("columna_columnas") or "columnas")
        metodo = str(parametros.get("metodo") or "auto")
        cuerpo = (
            _R_CANONICO
            + f"en_filas <- datos[[{_r_texto(filas_c)}]]\n"
            + f"en_columnas <- datos[[{_r_texto(columnas_c)}]]\n"
            + 'completas <- !is.na(en_filas) & en_filas != "" &\n'
            + '  !is.na(en_columnas) & en_columnas != ""  # ausentes fuera, contados\n'
            # La categoría escrita «sin valor» se distingue, como en
            # la pieza; los ausentes ya quedaron fuera con completas.
            # Y la misma fecha o el mismo número en dos escrituras es
            # una sola fila/columna del cruce, según su tipo.
            + f"en_filas <- .etiqueta_canonica(en_filas, {_r_texto(tipo_de(filas_c))})\n"
            + f"en_columnas <- .etiqueta_canonica(en_columnas, "
            f"{_r_texto(tipo_de(columnas_c))})\n"
            + "cruce <- table(en_filas[completas], en_columnas[completas])\n"
            "# Supuestos: cada fila una observación independiente; esperados\n"
            "# si no hubiera asociación (la regla de 5 avisa, no decide sola).\n"
            "esperados <- outer(rowSums(cruce), colSums(cruce)) / sum(cruce)\n"
            "min(esperados); sum(esperados < 5)\n"
            f"# Método elegido en la pieza: {metodo}. Automático: Fisher en\n"
            "# 2x2 con esperado pequeño; si no, chi-cuadrado (p simulado\n"
            "# con la semilla de arriba si algún esperado es menor que 5).\n"
            "es_2x2 <- nrow(cruce) == 2 && ncol(cruce) == 2\n"
            + (
                'metodo <- if (es_2x2 && min(esperados) < 5) "fisher" else "chi"\n'
                if metodo == "auto"
                else f'metodo <- "{"fisher" if metodo == "fisher" else "chi"}"\n'
            )
            + 'simular <- (metodo == "chi" && min(esperados) < 5) ||\n'
            '  (metodo == "fisher" && !es_2x2)\n'
            'contraste <- if (metodo == "fisher") {\n'
            "  fisher.test(cruce, simulate.p.value = simular, B = 10000)\n"
            "} else {\n"
            "  chisq.test(cruce, correct = FALSE,\n"
            "             simulate.p.value = simular, B = 10000)\n"
            "}\n"
            "chi <- sum((cruce - esperados)^2 / esperados)\n"
            "cramer_v <- sqrt(chi / (sum(cruce) *\n"
            "  min(nrow(cruce) - 1, ncol(cruce) - 1)))\n"
            "# El valor p no es un veredicto: mira conteos y V de Cramér.\n"
            "resultado <- list(\n"
            "  tabla = cbind(categoria = rownames(cruce),\n"
            "                as.data.frame.matrix(cruce)),\n"
            "  cifra = c(p_valor = contraste$p.value, chi_cuadrado = chi,\n"
            "            cramer_v = cramer_v,\n"
            "            esperado_minimo = min(esperados)))\n"
        )
    elif pieza.tipo == "correlacion":
        columna_x = str(parametros.get("columna_x") or "x")
        columna_y = str(parametros.get("columna_y") or "y")
        metodo = str(parametros.get("metodo") or "ambos")
        cuerpo = (
            _R_CANONICO + f"x <- .numero_tipo(datos[[{_r_texto(columna_x)}]], "
            f"{_r_texto(tipo_de(columna_x))})\n"
            f"y <- .numero_tipo(datos[[{_r_texto(columna_y)}]], "
            f"{_r_texto(tipo_de(columna_y))})\n"
            "completas <- !is.na(x) & !is.na(y)  # ausentes fuera, contados\n"
            "x <- x[completas]; y <- y[completas]\n"
            "# Supuestos: filas independientes; Pearson supone relación\n"
            "# recta y lo mueven los extremos; Spearman va por rangos.\n"
            "# Correlación no es causa.\n"
            f"# Método elegido en la pieza: {metodo}.\n"
        )
        if metodo in ("ambos", "pearson"):
            cuerpo += (
                'pearson <- cor.test(x, y, method = "pearson")\n'
                "pearson$estimate; pearson$conf.int; pearson$p.value\n"
            )
        if metodo in ("ambos", "spearman"):
            cuerpo += (
                "# Spearman: R no da intervalo aquí; con empates el p es\n"
                "# aproximado.\n"
                'spearman <- suppressWarnings(cor.test(x, y, method = "spearman"))\n'
                "spearman$estimate; spearman$p.value\n"
            )
        cuerpo += "resultado <- data.frame(\n" + (
            '  metodo = c("Pearson", "Spearman"),\n'
            "  coeficiente = c(unname(pearson$estimate),\n"
            "                  unname(spearman$estimate)),\n"
            "  filas_usadas = length(x),\n"
            "  valor_p = c(pearson$p.value, spearman$p.value))\n"
            if metodo == "ambos"
            else f'  metodo = "{"Pearson" if metodo == "pearson" else "Spearman"}",\n'
            f"  coeficiente = unname({metodo}$estimate),\n"
            "  filas_usadas = length(x),\n"
            f"  valor_p = {metodo}$p.value)\n"
        )
    elif pieza.tipo == "regresion":
        respuesta = str(parametros.get("columna_respuesta") or "respuesta")
        predictoras = columnas_predictoras(pieza) or ["predictora"]
        asignaciones = _R_CANONICO + "".join(
            f"datos[[{_r_texto(nombre)}]] <- .numero_tipo("
            f"datos[[{_r_texto(nombre)}]], {_r_texto(tipo_de(nombre))})\n"
            for nombre in [respuesta, *predictoras]
        )
        # Nombres internos y/x1/x2: la fórmula no necesita comillas
        # invertidas (prohibidas en el código tocado) aunque tus
        # columnas lleven espacios.
        formula = " + ".join(f"x{i}" for i in range(1, len(predictoras) + 1))
        cuerpo = (
            asignaciones
            + "# Solo filas completas: los ausentes quedan fuera y se cuentan.\n"
            + "completas <- complete.cases(datos[, c("
            + ", ".join(_r_texto(nombre) for nombre in [respuesta, *predictoras])
            + "), drop = FALSE])\n"
            + "modelo_datos <- datos[completas, , drop = FALSE]\n"
            + "para_modelo <- data.frame(\n"
            + f"  y = modelo_datos[[{_r_texto(respuesta)}]]"
            + "".join(
                f",\n  x{i} = modelo_datos[[{_r_texto(nombre)}]]"
                for i, nombre in enumerate(predictoras, start=1)
            )
            + ")\n"
            + "# Supuestos: relación recta, filas independientes y, para\n"
            + "# los p, residuos con forma de campana y dispersión parecida.\n"
            + "# Regresión no es causa.\n"
            + f"modelo <- lm(y ~ {formula}, para_modelo)  # segundo argumento: los datos\n"
            + "summary(modelo)  # coeficientes, errores estándar, t, p y R2\n"
            + "graphics::plot(fitted(modelo), residuals(modelo))\n"
            + "# residuos: sin patrón alrededor del cero es lo bueno\n"
            + "graphics::abline(h = 0, lty = 2)\n"
            + "# La tabla que pasa son los residuos fila a fila.\n"
            + "resultado <- data.frame(fila = which(completas),\n"
            + f"  {_r_texto(respuesta)} = modelo_datos[[{_r_texto(respuesta)}]],\n"
            + "".join(
                f"  {_r_texto(nombre)} = modelo_datos[[{_r_texto(nombre)}]],\n"
                for nombre in predictoras
            )
            + "  ajustado = fitted(modelo), residuo = residuals(modelo),\n"
            + "  check.names = FALSE)\n"
        )
    elif pieza.tipo == "serie_temporal":
        columna_tiempo = str(parametros.get("columna_tiempo") or "tiempo")
        columna_valor = str(parametros.get("columna_valor") or "valor")
        periodo = entero_param(pieza, "periodo_estacional", 12) or 0
        pasos = entero_param(pieza, "pasos_prevision", 3) or 3
        ventana = entero_param(pieza, "ventana_media_movil", 0) or 0
        cuerpo = (
            _R_CANONICO + ".clave_tiempo <- function(x) {\n"
            "  # La misma clave que ordena la pieza: número, o fecha\n"
            "  # ISO / dd/mm/aaaa; ordenar el texto «01/02/2025»\n"
            "  # lexicográficamente desordenaba la serie.\n"
            "  numero <- .numero(x)\n"
            "  if (!all(is.na(numero))) return(numero)\n"
            "  texto <- trimws(as.character(x))\n"
            '  for (formato in c("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y",\n'
            '                    "%Y/%m/%d", "%d/%m/%y")) {\n'
            "    fecha <- suppressWarnings(as.Date(substr(texto, 1, 10),\n"
            "                                      format = formato))\n"
            "    if (!all(is.na(fecha))) return(as.numeric(fecha))\n"
            "  }\n"
            "  rep(NA_real_, length(x))\n"
            "}\n"
            f"clave <- .clave_tiempo(datos[[{_r_texto(columna_tiempo)}]])\n"
            f"valores_todos <- .numero_tipo(datos[[{_r_texto(columna_valor)}]], "
            f"{_r_texto(tipo_de(columna_valor))})\n"
            "completas <- !is.na(clave) & !is.na(valores_todos)\n"
            "orden <- order(clave[completas])\n"
            "serie <- datos[completas, , drop = FALSE][orden, , drop = FALSE]\n"
            "clave <- clave[completas][orden]\n"
            "valores <- valores_todos[completas][orden]\n"
            'if (anyDuplicated(clave)) stop("Hay tiempos repetidos: junta '
            'esos pasos antes de la serie.")\n'
            "n <- length(valores); t <- seq_len(n)\n"
            f"periodo <- {periodo}  # 12 mensual, 7 semanal, 0 sin estacionalidad\n"
            f"pasos <- {pasos}\n"
            f"ventana <- {ventana}  # 0 = automática: el periodo, o 3\n"
            "ventana <- if (ventana > 0) ventana else if (periodo >= 2) periodo else 3\n"
            "ventana <- min(ventana, n)\n"
            "# Media móvil centrada (bordes sin valor, declarado).\n"
            "media_movil <- as.numeric(filter(valores,\n"
            "  rep(1 / ventana, ventana), sides = 2))\n"
            "# Modelo aditivo declarado: tendencia recta + estacional.\n"
            "# La previsión supone que el patrón sigue: no promete acierto.\n"
            "estacional <- periodo >= 2 && n >= 2 * periodo && n > periodo + 2\n"
            "if (estacional) {\n"
            "  posicion <- factor((t - 1) %% periodo + 1)\n"
            "  modelo <- lm(valores ~ t + posicion)\n"
            "  futuro <- data.frame(t = (n + 1):(n + pasos),\n"
            "    posicion = factor(((n + 1):(n + pasos) - 1) %% periodo + 1,\n"
            "                      levels = levels(posicion)))\n"
            '  indices <- c(0, coef(modelo)[paste0("posicion", 2:periodo)])\n'
            "  media_indices <- mean(indices)\n"
            "  estacional_de <- function(tt) indices[(tt - 1) %% periodo + 1] - media_indices\n"
            "  tendencia_de <- function(tt) coef(modelo)[1] +\n"
            "    coef(modelo)[2] * tt + media_indices\n"
            "} else {\n"
            "  modelo <- lm(valores ~ t)\n"
            "  futuro <- data.frame(t = (n + 1):(n + pasos))\n"
            "  estacional_de <- function(tt) rep(0, length(tt))\n"
            "  tendencia_de <- function(tt) coef(modelo)[1] + coef(modelo)[2] * tt\n"
            "}\n"
            "prevision <- predict(modelo, newdata = futuro,\n"
            '                     interval = "prediction", level = 0.95)\n'
            "resultado <- data.frame(\n"
            f"  {_r_texto(columna_tiempo)} = c(as.character("
            f"serie[[{_r_texto(columna_tiempo)}]]), rep(NA, pasos)),\n"
            f"  {_r_texto(columna_valor)} = c(valores, rep(NA, pasos)),\n"
            "  tendencia = tendencia_de(c(t, (n + 1):(n + pasos))),\n"
            '  "media móvil" = c(media_movil, rep(NA, pasos)),\n'
            "  estacional = estacional_de(c(t, (n + 1):(n + pasos))),\n"
            "  ajustado = c(fitted(modelo), rep(NA, pasos)),\n"
            "  resto = c(residuals(modelo), rep(NA, pasos)),\n"
            '  "previsión" = c(rep(NA, n), prevision[, "fit"]),\n'
            '  "intervalo mínimo" = c(rep(NA, n), prevision[, "lwr"]),\n'
            '  "intervalo máximo" = c(rep(NA, n), prevision[, "upr"]),\n'
            "  check.names = FALSE)\n"
        )
    elif pieza.tipo == "palabras_repetidas":
        columna_texto = str(parametros.get("columna_texto") or "texto")
        top_n = entero_param(pieza, "top_n", 20) or 20
        minimo_letras = entero_param(pieza, "minimo_letras", 3) or 3
        quitar_vacias = str(parametros.get("quitar_vacias") or "si") == "si"
        lista_vacias = parametros.get("palabras_vacias")
        if isinstance(lista_vacias, str) and lista_vacias.strip():
            vacias = [
                _clave_palabra(trozo.strip())
                for trozo in re.split(r"[,\s]+", lista_vacias)
                if trozo.strip()
            ]
        else:
            vacias = [_clave_palabra(palabra) for palabra in PALABRAS_VACIAS_ES]
        vacias_r = ", ".join(_r_texto(palabra) for palabra in dict.fromkeys(vacias))
        cuerpo = (
            "# Contar palabras con R base: sin mayúsculas ni acentos\n"
            "# (la ñ se respeta con chartr explícito, porque tolower\n"
            "# con locale C no baja las mayúsculas acentuadas). No\n"
            "# lematiza ni entiende negaciones, como la pieza.\n"
            f"textos <- as.character(datos[[{_r_texto(columna_texto)}]])\n"
            'textos[is.na(textos)] <- ""\n'
            'respuestas <- textos[trimws(textos) != ""]\n'
            "bajar <- function(x) {\n"
            '  x <- chartr("ÁÉÍÓÚÜÑ", "áéíóúüñ", x)\n'
            "  x <- tolower(x)\n"
            '  chartr("áéíóúü", "aeiouu", x)\n'
            "}\n"
            "palabras_por_respuesta <- strsplit(bajar(respuestas),\n"
            '  "[^a-zñ]+", perl = TRUE)\n'
            "palabras_por_respuesta <- lapply(palabras_por_respuesta,\n"
            "  function(x) x[nzchar(x)])\n"
            f"minimo_letras <- {minimo_letras}\n"
            "palabras_por_respuesta <- lapply(palabras_por_respuesta,\n"
            "  function(x) x[nchar(x) >= minimo_letras])\n"
            + (
                f"vacias <- c({vacias_r})\n"
                "palabras_por_respuesta <- lapply(palabras_por_respuesta,\n"
                "  function(x) x[!x %in% vacias])\n"
                if quitar_vacias
                else "# Sin quitar palabras vacías, como elegiste.\n"
            )
            + "todas <- unlist(palabras_por_respuesta)\n"
            "conteos <- sort(table(todas), decreasing = TRUE)\n"
            "en_respuestas <- table(unlist(lapply(\n"
            "  palabras_por_respuesta, unique)))\n"
            f"top <- head(conteos, {top_n})\n"
            "resultado <- list(\n"
            "  tabla = data.frame(palabra = names(top),\n"
            "    veces = as.integer(top),\n"
            "    en_cuantas_respuestas = as.integer(\n"
            "      en_respuestas[names(top)]),\n"
            "    porcentaje = 100 * as.numeric(top) / length(todas),\n"
            "    stringsAsFactors = FALSE),\n"
            "  cifra = c(palabras_contadas = length(todas),\n"
            "    palabras_distintas = length(conteos),\n"
            "    respuestas_con_texto = length(respuestas)))\n"
        )
    elif pieza.tipo == "curva_roc":
        columna_realidad = str(parametros.get("columna_realidad") or "realidad")
        columna_puntuacion = str(parametros.get("columna_puntuacion") or "puntuacion")
        valor_si = str(parametros.get("valor_si") or "sí")
        direccion = str(parametros.get("direccion") or "mayor_es_si")
        nivel = _decimal_param(parametros, "nivel_confianza", 0.95)
        umbral_texto = str(parametros.get("umbral") or "").strip()
        umbral_numero = _decimal_param(parametros, "umbral", float("nan"))
        umbral_r = repr(umbral_numero) if math.isfinite(umbral_numero) else "NA_real_"
        cuerpo = (
            _R_CANONICO
            + "# Curva ROC y AUC con R base: AUC por rangos (empates\n"
            + "# promediados) e intervalo de DeLong en escala logit,\n"
            + "# truncado a [0, 1]. Sin paquetes nuevos.\n"
            + f"realidad <- .etiqueta_canonica(datos[[{_r_texto(columna_realidad)}]], "
            f"{_r_texto(tipo_de(columna_realidad))})\n"
            + f"puntuacion <- .numero_tipo(datos[[{_r_texto(columna_puntuacion)}]], "
            f"{_r_texto(tipo_de(columna_puntuacion))})\n"
            + 'completas <- !is.na(puntuacion) & realidad != "sin valor"\n'
            + "realidad <- realidad[completas]; puntuacion <- puntuacion[completas]\n"
            + (
                "puntuacion <- -puntuacion  # menor puntuación, más «sí»\n"
                if direccion == "menor_es_si"
                else ""
            )
            + f"es_si <- realidad == {_r_texto(valor_si)}\n"
            + "positivos <- puntuacion[es_si]; negativos <- puntuacion[!es_si]\n"
            + "n_si <- length(positivos); n_no <- length(negativos)\n"
            + 'if (n_si == 0 || n_no == 0) stop(paste0("Hacen falta casos de ",\n'
            + '  "«sí» y de «no» con puntuación."))\n'
            + "auc <- (sum(rank(puntuacion)[es_si]) - n_si * (n_si + 1) / 2) /\n"
            + "  (n_si * n_no)\n"
            + "# Componentes de DeLong: cuánto ordena bien cada caso.\n"
            + "comparar <- outer(positivos, negativos,\n"
            + "  function(a, b) (a > b) + 0.5 * (a == b))\n"
            + "v_si <- rowMeans(comparar); v_no <- colMeans(comparar)\n"
            + "varianza <- var(v_si) / n_si + var(v_no) / n_no\n"
            + f"nivel <- {nivel!r}\n"
            + "z <- qnorm(1 - (1 - nivel) / 2)\n"
            + "if (auc <= 0 || auc >= 1 || varianza <= 0) {\n"
            + "  ic_min <- auc; ic_max <- auc  # sin variación: intervalo puntual\n"
            + "} else {\n"
            + "  error_logit <- sqrt(varianza) / (auc * (1 - auc))\n"
            + "  ic_min <- plogis(qlogis(auc) - z * error_logit)\n"
            + "  ic_max <- plogis(qlogis(auc) + z * error_logit)\n"
            + "}\n"
            + "ic_min <- max(0, min(1, ic_min)); ic_max <- max(0, min(1, ic_max))\n"
            + "# Tabla de umbrales y curva (1 - especificidad, sensibilidad).\n"
            + "umbrales <- sort(unique(puntuacion), decreasing = TRUE)\n"
            + "filas <- lapply(umbrales, function(umbral) {\n"
            + "  vp <- sum(positivos >= umbral); fp <- sum(negativos >= umbral)\n"
            + "  fn <- n_si - vp; vn <- n_no - fp\n"
            + "  data.frame(umbral = "
            + ("-umbral" if direccion == "menor_es_si" else "umbral")
            + ", verdaderos_positivos = vp,\n"
            + "    falsos_positivos = fp, verdaderos_negativos = vn,\n"
            + "    falsos_negativos = fn, sensibilidad = vp / n_si,\n"
            + "    especificidad = vn / n_no,\n"
            + "    indice_youden = vp / n_si + vn / n_no - 1)\n"
            + "})\n"
            + "tabla_umbrales <- Reduce(rbind, filas)\n"
            + (
                f"umbral_elegido <- {umbral_r}\n"
                if umbral_texto
                else "# Umbral sugerido: el de Youden (equilibra\n"
                "# sensibilidad y especificidad), no una orden.\n"
                "umbral_elegido <- tabla_umbrales$umbral[\n"
                "  which.max(tabla_umbrales$indice_youden)]\n"
            )
            + "plot(1 - tabla_umbrales$especificidad,\n"
            + '     tabla_umbrales$sensibilidad, type = "l",\n'
            + '     xlab = "1 - especificidad", ylab = "sensibilidad")\n'
            + "abline(0, 1, lty = 2)  # diagonal del azar (AUC 0,5)\n"
            + "resultado <- list(tabla = tabla_umbrales,\n"
            + "  cifra = c(auc = auc, ic_min = ic_min, ic_max = ic_max,\n"
            + "    casos_si = n_si, casos_no = n_no,\n"
            + "    umbral = umbral_elegido))\n"
        )
    elif pieza.tipo in ("grafico_investigacion", "grafico"):
        # El número español («1.234,56 €») llega character a R: sin
        # numero las 9 variantes caían y la pieza sí calculaba.
        if pieza.tipo == "grafico_investigacion":
            tipo_inv = str(parametros.get("tipo_investigacion") or "dispersion_recta")
        else:
            tipo_inv = str(parametros.get("tipo_grafico") or "barras")
        columna_x = str(parametros.get("columna_x") or "x")
        columna_y = str(parametros.get("columna_y") or "y")
        columna_grupo = str(parametros.get("columna_grupo") or "grupo")
        previo = (
            _R_CANONICO + f"x <- .numero_tipo(datos[[{_r_texto(columna_x)}]], "
            f"{_r_texto(tipo_de(columna_x))})\n"
            + f"y <- .numero_tipo(datos[[{_r_texto(columna_y)}]], "
            f"{_r_texto(tipo_de(columna_y))})\n" + "completas <- !is.na(x) & !is.na(y)\n"
        )
        if tipo_inv in ("dispersion", "dispersion_recta"):
            cuerpo = previo + (
                "plot(x[completas], y[completas],\n"
                f"  xlab = {_r_texto(columna_x)}, ylab = {_r_texto(columna_y)})\n"
                + (
                    "abline(lm(y[completas] ~ x[completas]))\n"
                    if tipo_inv == "dispersion_recta"
                    else ""
                )
            )
        elif tipo_inv == "residuos":
            cuerpo = previo + (
                "plot(x[completas], y[completas],\n"
                f"  xlab = {_r_texto(columna_x)}, ylab = {_r_texto(columna_y)})\n"
                "abline(h = 0, lty = 2)  # sin patrón alrededor del cero es lo bueno\n"
            )
        elif tipo_inv == "histograma":
            intervalos = entero_param(pieza, "intervalos", 0) or 0
            cuerpo = previo + (
                "valores <- y[!is.na(y)]\n"
                + (
                    f"intervalos <- {intervalos}\n"
                    if intervalos
                    else "# Automático como la pieza: raíz de Sturges acotada.\n"
                    "intervalos <- min(50, max(1, ceiling(log2(length(valores))) + 1))\n"
                )
                + "cortes <- seq(min(valores), max(valores),\n"
                "              length.out = intervalos + 1)\n"
                "hist(valores, breaks = cortes, right = FALSE,\n"
                "     include.lowest = TRUE,\n"
                f'     xlab = {_r_texto(columna_y)}, main = "")\n'
            )
        elif tipo_inv == "densidad":
            cuerpo = previo + (
                "valores <- y[!is.na(y)]\n"
                "plot(density(valores, n = 64),\n"
                f'  xlab = {_r_texto(columna_y)}, main = "")\n'
                "# Curva suavizada: el área es 1 y la altura no es un conteo.\n"
            )
        elif tipo_inv == "caja_grupo":
            cuerpo = (
                _R_CANONICO + f"y <- .numero_tipo(datos[[{_r_texto(columna_y)}]], "
                f"{_r_texto(tipo_de(columna_y))})\n"
                + f"grupo <- .etiqueta_canonica(datos[[{_r_texto(columna_grupo)}]], "
                f"{_r_texto(tipo_de(columna_grupo))})\n"
                + "# «cajas» guarda las cifras de cada caja (cuartiles,\n"
                + "# mediana, atípicos y filas) para inspeccionarlas.\n"
                + "cajas <- boxplot(y ~ grupo,\n"
                + f"  xlab = {_r_texto(columna_grupo)}, ylab = {_r_texto(columna_y)})\n"
            )
        elif tipo_inv == "violin":
            ancho = str(parametros.get("ancho_violin") or "igual")
            cuerpo = (
                _R_CANONICO + f"y <- .numero_tipo(datos[[{_r_texto(columna_y)}]], "
                f"{_r_texto(tipo_de(columna_y))})\n"
                + f"grupo <- .etiqueta_canonica(datos[[{_r_texto(columna_grupo)}]], "
                f"{_r_texto(tipo_de(columna_grupo))})\n"
                + "# Violín por grupo con R base: densidad suavizada\n"
                + "# (density + polygon) y la caja dentro (cuartiles y\n"
                + "# mediana). Ancho "
                + (
                    "proporcional a las filas de cada grupo.\n"
                    if ancho == "proporcional_n"
                    else "igual para todos los grupos.\n"
                )
                + "grupos <- unique(grupo[!is.na(y)])\n"
                + "por_grupo <- split(y[!is.na(y)], grupo[!is.na(y)])\n"
                + "por_grupo <- por_grupo[grupos]\n"
                + "plot(NULL, xlim = c(0.5, length(grupos) + 0.5),\n"
                + '     ylim = range(y, na.rm = TRUE), xaxt = "n",\n'
                + f"     xlab = {_r_texto(columna_grupo)}, ylab = {_r_texto(columna_y)})\n"
                + "axis(1, at = seq_along(grupos), labels = grupos)\n"
                + "maximo_n <- max(lengths(por_grupo))\n"
                + "for (i in seq_along(por_grupo)) {\n"
                + "  valores <- por_grupo[[i]]\n"
                + "  if (length(valores) < 2 || length(unique(valores)) < 2) next\n"
                + "  densidad <- density(valores, n = 64)\n"
                + "  escala <- "
                + ("length(valores) / maximo_n\n" if ancho == "proporcional_n" else "1\n")
                + "  semiancho <- densidad$y / max(densidad$y) * 0.4 * escala\n"
                + "  polygon(c(i - semiancho, rev(i + semiancho)),\n"
                + "          c(densidad$x, rev(densidad$x)),\n"
                + '          col = grDevices::adjustcolor("grey", 0.4))\n'
                + "  cuartiles <- quantile(valores, c(0.25, 0.5, 0.75),\n"
                + "                        names = FALSE)\n"
                + "  rect(i - 0.08, cuartiles[1], i + 0.08, cuartiles[3])\n"
                + "  segments(i - 0.08, cuartiles[2], i + 0.08, cuartiles[2],\n"
                + "           lwd = 2)\n"
                + "}\n"
            )
        elif tipo_inv == "serie_prevision":
            nombre_prevision = str(parametros.get("columna_prevision") or "").strip()
            nombre_min = str(parametros.get("columna_intervalo_min") or "").strip()
            nombre_max = str(parametros.get("columna_intervalo_max") or "").strip()
            cuerpo = previo + (
                'plot(y, type = "l",\n'
                f"  xlab = {_r_texto(columna_x)}, ylab = {_r_texto(columna_y)})\n"
            )
            if nombre_min and nombre_max:
                cuerpo += (
                    f"minimo <- .numero_tipo(datos[[{_r_texto(nombre_min)}]], "
                    f"{_r_texto(tipo_de(nombre_min))})\n"
                    f"maximo <- .numero_tipo(datos[[{_r_texto(nombre_max)}]], "
                    f"{_r_texto(tipo_de(nombre_max))})\n"
                    "ok <- !is.na(minimo) & !is.na(maximo)\n"
                    "polygon(c(which(ok), rev(which(ok))),\n"
                    "        c(maximo[ok], rev(minimo[ok])),\n"
                    '        col = grDevices::adjustcolor("grey", 0.3), border = NA)\n'
                    'lines(y, type = "l")\n'
                )
            if nombre_prevision:
                cuerpo += (
                    f"lines(.numero_tipo(datos[[{_r_texto(nombre_prevision)}]], "
                    f"{_r_texto(tipo_de(nombre_prevision))}), lty = 2)\n"
                )
        elif tipo_inv == "barras":
            cuerpo = previo + (
                "barplot(y,\n"
                f"  names.arg = datos[[{_r_texto(columna_x)}]],\n"
                f"  xlab = {_r_texto(columna_x)}, ylab = {_r_texto(columna_y)})\n"
            )
        elif tipo_inv == "linea":
            cuerpo = previo + (
                'plot(y, type = "l",\n'
                f"  xlab = {_r_texto(columna_x)}, ylab = {_r_texto(columna_y)})\n"
            )
        else:
            # Presentación nueva: categoría (y grupo) como etiqueta
            # según su tipo y valor numérico, como la pieza. Donde la
            # categoría se repite se suma; donde manda el orden, no.
            previo_categoria = (
                _R_CANONICO + f"categoria <- .etiqueta_canonica(datos[[{_r_texto(columna_x)}]], "
                f"{_r_texto(tipo_de(columna_x))})\n"
                + f"valor <- .numero_tipo(datos[[{_r_texto(columna_y)}]], "
                f"{_r_texto(tipo_de(columna_y))})\n"
            )
            if tipo_inv in TIPOS_GRAFICO_CON_GRUPO:
                previo_categoria += (
                    f"grupo <- .etiqueta_canonica(datos[[{_r_texto(columna_grupo)}]], "
                    f"{_r_texto(tipo_de(columna_grupo))})\n"
                    'completas <- !is.na(valor) & categoria != "sin valor" &\n'
                    '  grupo != "sin valor"\n'
                    "categoria <- categoria[completas]; grupo <- grupo[completas]\n"
                    "valor <- valor[completas]\n"
                    "# Suma por categoría x grupo, orden de llegada.\n"
                    "categorias <- unique(categoria); grupos <- unique(grupo)\n"
                    "matriz <- matrix(0, nrow = length(grupos),\n"
                    "                 ncol = length(categorias),\n"
                    "                 dimnames = list(grupos, categorias))\n"
                    "for (i in seq_along(valor)) {\n"
                    "  matriz[grupo[i], categoria[i]] <-\n"
                    "    matriz[grupo[i], categoria[i]] + valor[i]\n"
                    "}\n"
                )
            else:
                previo_categoria += (
                    'completas <- !is.na(valor) & categoria != "sin valor"\n'
                    "categoria <- categoria[completas]; valor <- valor[completas]\n"
                )
            if tipo_inv in ("tarta", "rosquilla"):
                umbral = _decimal_param(parametros, "umbral_otras_pct", 0.0)
                cuerpo = previo_categoria + (
                    "# Suma por categoría, orden de llegada; «Otras»\n"
                    f"# junta lo que quede por debajo del {umbral:g} %.\n"
                    "porciones <- tapply(valor, factor(categoria,\n"
                    "  levels = unique(categoria)), sum)\n"
                    'if (any(porciones < 0)) stop(paste0("La tarta no admite ",\n'
                    '  "valores negativos."))\n'
                    "total <- sum(porciones)\n"
                    'if (total <= 0) stop("La tarta suma cero.")\n'
                    f"umbral <- {umbral!r}\n"
                    "pequenas <- 100 * porciones / total < umbral\n"
                    "if (umbral > 0 && any(pequenas) && !all(pequenas)) {\n"
                    "  porciones <- c(porciones[!pequenas],\n"
                    "                 Otras = sum(porciones[pequenas]))\n"
                    "}\n"
                    'etiquetas <- paste0(names(porciones), " · ",\n'
                    '  round(100 * porciones / total, 1), " %")\n'
                    + (
                        "# Rosquilla: tarta con el centro tapado.\n"
                        "pie(porciones, labels = etiquetas)\n"
                        "symbols(0, 0, circles = 0.55, inches = FALSE,\n"
                        '        add = TRUE, bg = "white", fg = NA)\n'
                        if tipo_inv == "rosquilla"
                        else "pie(porciones, labels = etiquetas)\n"
                    )
                )
            elif tipo_inv == "piramide":
                en_porcentaje = str(parametros.get("piramide_en") or "conteo") == "porcentaje"
                cuerpo = previo_categoria + (
                    "# Pirámide: dos grupos enfrentados por tramo; el\n"
                    "# primer grupo va a la izquierda (negativo al dibujar).\n"
                    'if (length(grupos) != 2) stop(paste0("La pirámide enfrenta ",\n'
                    '  "exactamente dos grupos."))\n'
                    + (
                        "matriz <- 100 * matriz / sum(matriz)  # % del total\n"
                        if en_porcentaje
                        else ""
                    )
                    + "izquierda <- matriz[1, ]\n"
                    "derecha <- matriz[2, ]\n"
                    "limite <- max(izquierda, derecha)\n"
                    "plot(NULL, xlim = c(-limite, limite),\n"
                    "     ylim = c(0.5, length(categorias) + 0.5),\n"
                    '     yaxt = "n",\n'
                    f"     xlab = {_r_texto(columna_y)}, "
                    f"ylab = {_r_texto(columna_x)})\n"
                    "axis(2, at = seq_along(categorias), labels = categorias)\n"
                    "rect(-izquierda, seq_along(categorias) - 0.4, 0,\n"
                    "     seq_along(categorias) + 0.4)\n"
                    "rect(0, seq_along(categorias) - 0.4, derecha,\n"
                    "     seq_along(categorias) + 0.4,\n"
                    '     col = grDevices::adjustcolor("grey", 0.5))\n'
                    "abline(v = 0)\n"
                    'legend("topright", legend = grupos, bty = "n")\n'
                )
            elif tipo_inv == "mapa_calor":
                cuerpo = previo_categoria + (
                    "# Mapa de calor: color del mínimo al máximo de las\n"
                    "# celdas; la cifra exacta va en la tabla de la pieza.\n"
                    "image(x = seq_along(categorias), y = seq_along(grupos),\n"
                    '      z = t(matriz), xaxt = "n", yaxt = "n",\n'
                    f"      xlab = {_r_texto(columna_x)}, "
                    f"ylab = {_r_texto(columna_grupo)})\n"
                    "axis(1, at = seq_along(categorias), labels = categorias)\n"
                    "axis(2, at = seq_along(grupos), labels = grupos)\n"
                )
            elif tipo_inv in ("barras_apiladas", "barras_agrupadas"):
                cuerpo = previo_categoria + (
                    "barplot(matriz, beside = "
                    + ("TRUE" if tipo_inv == "barras_agrupadas" else "FALSE")
                    + ", legend.text = grupos,\n"
                    f"        xlab = {_r_texto(columna_x)}, "
                    f"ylab = {_r_texto(columna_y)})\n"
                )
            elif tipo_inv == "barras_horizontales":
                cuerpo = previo_categoria + (
                    "barplot(valor, horiz = TRUE, names.arg = categoria,\n"
                    f"        xlab = {_r_texto(columna_y)}, "
                    f"ylab = {_r_texto(columna_x)})\n"
                )
            elif tipo_inv == "area":
                cuerpo = previo_categoria + (
                    "# Área: línea con relleno hasta el cero, en el\n"
                    "# orden que llega la tabla.\n"
                    'plot(valor, type = "l", xaxt = "n",\n'
                    f"     xlab = {_r_texto(columna_x)}, "
                    f"ylab = {_r_texto(columna_y)})\n"
                    "axis(1, at = seq_along(categoria), labels = categoria)\n"
                    "polygon(c(seq_along(valor), rev(seq_along(valor))),\n"
                    "        c(valor, rep(0, length(valor))),\n"
                    '        col = grDevices::adjustcolor("grey", 0.4))\n'
                    'lines(valor, type = "l")\n'
                )
            elif tipo_inv == "embudo":
                cuerpo = previo_categoria + (
                    "# Embudo: cada fila un paso, en orden; conversión\n"
                    "# contra el primer paso y contra el anterior.\n"
                    'if (any(valor < 0)) stop(paste0("El embudo no admite ",\n'
                    '  "valores negativos."))\n'
                    "porcentaje <- 100 * valor / valor[1]\n"
                    "barplot(valor, horiz = TRUE, names.arg = paste0(\n"
                    '  categoria, " · ", round(porcentaje, 1), " %"),\n'
                    f"        xlab = {_r_texto(columna_y)})\n"
                )
            elif tipo_inv == "cascada":
                cuerpo = previo_categoria + (
                    "# Cascada: cada fila un cambio (+/-); cada barra va\n"
                    "# del acumulado anterior al nuevo.\n"
                    "acumulado <- cumsum(valor)\n"
                    "desde <- c(0, head(acumulado, -1))\n"
                    "plot(NULL, xlim = c(0.5, length(valor) + 0.5),\n"
                    '     ylim = range(c(0, desde, acumulado)), xaxt = "n",\n'
                    f"     xlab = {_r_texto(columna_x)}, "
                    f"ylab = {_r_texto(columna_y)})\n"
                    "axis(1, at = seq_along(categoria), labels = categoria)\n"
                    "rect(seq_along(valor) - 0.4, pmin(desde, acumulado),\n"
                    "     seq_along(valor) + 0.4, pmax(desde, acumulado))\n"
                )
            else:
                cuerpo = previo_categoria + (
                    f"# Tipo de gráfico no reconocido: {tipo_inv}. Elige\n"
                    "# uno de los tipos de la pieza.\n"
                    'plot(valor, type = "l")\n'
                )
    elif pieza.tipo == "salida_dashboard":
        cuerpo = (
            "# Esta pieza no calcula: manda al Dashboard lo que le "
            "conectes,\n# tal cual lo calculó cada pieza de origen. "
            "Desde el Dashboard\n# se exporta a PDF, HTML o PNG.\n"
        )
    else:  # texto_huecos
        plantilla = str(parametros.get("plantilla") or "subió un {x} %")
        # Argumentos en el orden en que los huecos salen en la
        # plantilla (repetidos incluidos), no en el de la lista de
        # huecos; y el «%» literal se escapa «%%» para sprintf, que
        # si no lo tomaba como formato y rompía o comía la cifra.
        nombres = _PATRON_HUECO.findall(plantilla)
        formato = _PATRON_HUECO.sub("%s", plantilla.replace("%", "%%"))
        argumentos = ", ".join(f"cifra_{nombre}" for nombre in nombres) or "cifra_x"
        cuerpo = (
            "# Cada cifra viene de la pieza conectada a su hueco.\n"
            f"texto <- sprintf({_r_texto(formato)}, {argumentos})\n"
            "texto\n"
        )
    return cabecera + cuerpo
