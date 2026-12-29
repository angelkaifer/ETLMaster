"""Código R canónico de resumir y detectar."""

from datetime import datetime
from zoneinfo import ZoneInfo

from etlmaster.dominio.piezas_banco import PiezaBanco

from .catalogo_base import _r_texto
from .ejecucion_detectar import _PATRONES_TEXTO
from .ejecucion_entrada import _columnas_param
from .piezas_codigo_r import CODIGO_R_NUMERO

# Etiqueta de grupo en R, la misma que en la pieza: el vacío forma su
# grupo «sin valor» (aggregate/table/split tiran los NA y el grupo
# vacío desaparecía) y una categoría que dice «sin valor» en los datos
# se distingue como «sin valor (escrito así en los datos)».
_R_ETIQUETAR_GRUPO = (
    "etiquetar_grupo <- function(x) {\n"
    "  x <- as.character(x)\n"
    '  escrito <- !is.na(x) & tolower(trimws(x)) == "sin valor"\n'
    '  x[escrito] <- paste0(x[escrito], " (escrito así en los datos)")\n'
    '  x[is.na(x) | trimws(x) == ""] <- "sin valor"\n'
    "  x\n"
    "}\n"
)


def _valor_grupo_r(etiqueta: str) -> str:
    """Valor en los datos de una etiqueta de grupo elegida en la pieza.

    «sin valor (escrito así en los datos)» es la etiqueta visible; en
    la columna el valor es «sin valor» (con su capitalización), y eso
    es lo que el código R debe comparar.
    """
    sufijo = " (escrito así en los datos)"
    if etiqueta.endswith(sufijo) and etiqueta[: -len(sufijo)].strip().casefold() == "sin valor":
        return etiqueta[: -len(sufijo)]
    return etiqueta


# Bloque canónico del código R generado: agrupar y comparar según
# el tipo de la columna, como la pieza (ver el comentario en R).
_R_CANONICO = (
    CODIGO_R_NUMERO
    + _R_ETIQUETAR_GRUPO
    + r"""
# Agrupar y comparar según el tipo de la columna, como la pieza: la
# misma fecha escrita de otra manera («05/02/2026» y «2026-02-05»), el
# mismo número («1», «1.0», «01») o el mismo instante con otra zona
# («10:00+01:00» y «09:00Z») son un solo grupo, con la etiqueta de la
# primera escritura. En texto manda el texto tal cual: «001» y «1»
# son códigos distintos. Sin tipo conocido («auto») solo se funde lo
# que la forma declara sin ambigüedad: fechas, instantes, porcentajes,
# duraciones y números con marca decimal o de moneda; los códigos
# «001»/«1» no se funden.
.clave_fecha <- function(x) {
  texto <- trimws(as.character(x)); texto[is.na(texto)] <- ""
  salida <- rep(NA_character_, length(texto))
  # La forma manda el formato: probar el ISO sobre «05/02/2026» lo
  # leía como año 5. Año primero si empieza por cuatro cifras; si no,
  # día/mes como en español.
  iso <- grepl("^[0-9]{4}[-/.][0-9]{1,2}[-/.][0-9]{1,2}$", texto)
  es <- grepl("^[0-9]{1,2}[-/.][0-9]{1,2}[-/.]([0-9]{2}|[0-9]{4})$", texto)
  for (formato in c("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d")) {
    falta <- iso & is.na(salida)
    if (any(falta)) {
      fecha <- suppressWarnings(as.Date(texto[falta], format = formato))
      salida[falta] <- format(fecha, "%Y-%m-%d")
    }
  }
  es_corto <- grepl("^[0-9]{1,2}[-/.][0-9]{1,2}[-/.][0-9]{2}$", texto)
  for (formato in c("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")) {
    falta <- es & !es_corto & is.na(salida)
    if (any(falta)) {
      fecha <- suppressWarnings(as.Date(texto[falta], format = formato))
      salida[falta] <- format(fecha, "%Y-%m-%d")
    }
  }
  # Año de dos cifras solo si de verdad trae dos: con %y, «29/02/2026»
  # se leía 2020 recortando el año.
  for (formato in c("%d/%m/%y", "%d-%m-%y", "%d.%m.%y")) {
    falta <- es_corto & is.na(salida)
    if (any(falta)) {
      fecha <- suppressWarnings(as.Date(texto[falta], format = formato))
      salida[falta] <- format(fecha, "%Y-%m-%d")
    }
  }
  # Mes en texto: «5 de febrero de 2026», «febrero 5, 2026», «5-feb-2026».
  con_letras <- is.na(salida) & grepl("[A-Za-z]", texto)
  if (any(con_letras)) {
    meses <- c(enero = 1, febrero = 2, marzo = 3, abril = 4, mayo = 5,
               junio = 6, julio = 7, agosto = 8, septiembre = 9,
               setiembre = 9, octubre = 10, noviembre = 11, diciembre = 12,
               ene = 1, feb = 2, mar = 3, abr = 4, may = 5, jun = 6,
               jul = 7, ago = 8, sep = 9, sept = 9, oct = 10, nov = 11,
               dic = 12)
    limpio <- tolower(texto[con_letras])
    acentos <- c("á", "é", "í", "ó", "ú")
    for (i in seq_along(acentos)) {
      limpio <- gsub(acentos[i], substring("aeiou", i, i), limpio,
                     fixed = TRUE)
    }
    dias <- "^(lunes|martes|miercoles|jueves|viernes|sabado|domingo)"
    limpio <- gsub(paste0(dias, "[.,]?[[:space:]]+"), "", limpio)
    for (nombre in names(meses)) {
      limpio <- gsub(paste0("\\b", nombre, "\\b\\.?"), meses[[nombre]], limpio)
    }
    limpio <- gsub("[,/-]", " ", limpio)
    limpio <- gsub("\\bde\\b", " ", limpio)
    limpio <- trimws(gsub("[[:space:]]+", " ", limpio))
    empieza_letra <- grepl("^[A-Za-z]", texto[con_letras])
    fecha <- rep(as.Date(NA), length(limpio))
    if (any(!empieza_letra)) {
      fecha[!empieza_letra] <- suppressWarnings(
        as.Date(limpio[!empieza_letra], format = "%d %m %Y"))
      falta <- !empieza_letra & is.na(fecha)
      if (any(falta)) fecha[falta] <- suppressWarnings(
        as.Date(limpio[falta], format = "%d %m %y"))
    }
    if (any(empieza_letra)) {
      fecha[empieza_letra] <- suppressWarnings(
        as.Date(limpio[empieza_letra], format = "%m %d %Y"))
    }
    salida[con_letras] <- format(fecha, "%Y-%m-%d")
  }
  salida
}
.parse_momento <- function(x) {
  # Instante desde fecha_hora en cualquier escritura: segundos desde
  # 1970 en UTC (sin zona, la hora de pared como si fuera UTC, como
  # compara la pieza) y si traía zona, porque «09:00» sin zona y
  # «09:00Z» no son el mismo valor al comparar igual.
  texto <- trimws(as.character(x)); texto[is.na(texto)] <- ""
  segundos <- rep(NA_real_, length(texto))
  con_zona <- rep(FALSE, length(texto))
  patron <- paste0(
    "^([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})",
    "(?:[T ]([0-9]{1,2}):([0-9]{2})(?::([0-9]{2})(?:\\.([0-9]+))?)?",
    "[[:space:]]*(a\\.?[[:space:]]?m\\.?|p\\.?[[:space:]]?m\\.?|am|pm)?",
    "[[:space:]]*(Z|z|[+-][0-9]{2}:?[0-9]{2})?)?$")
  patron_es <- paste0(
    "^([0-9]{1,2})[/.-]([0-9]{1,2})[/.-]([0-9]{2}|[0-9]{4})",
    "(?:[[:space:]]+([0-9]{1,2}):([0-9]{2})(?::([0-9]{2})(?:\\.([0-9]+))?)?",
    "[[:space:]]*(a\\.?[[:space:]]?m\\.?|p\\.?[[:space:]]?m\\.?|am|pm)?",
    "[[:space:]]*(Z|z|[+-][0-9]{2}:?[0-9]{2})?)?$")
  for (i in seq_along(texto)) {
    trozos <- regmatches(texto[i], regexec(patron, texto[i]))[[1]]
    es <- FALSE
    if (length(trozos) != 10) {
      trozos <- regmatches(texto[i], regexec(patron_es, texto[i]))[[1]]
      es <- TRUE
    }
    if (length(trozos) != 10) next
    if (es) {
      dia <- as.integer(trozos[2]); mes <- as.integer(trozos[3])
      anio <- as.integer(trozos[4])
      if (nchar(trozos[4]) == 2) anio <- if (anio <= 49) 2000 + anio else 1900 + anio
    } else {
      anio <- as.integer(trozos[2]); mes <- as.integer(trozos[3])
      dia <- as.integer(trozos[4])
    }
    fecha <- suppressWarnings(as.Date(sprintf("%04d-%02d-%02d", anio, mes, dia)))
    if (is.na(fecha)) next
    hora <- if (nzchar(trozos[5])) as.integer(trozos[5]) else 0L
    minuto <- if (nzchar(trozos[6])) as.integer(trozos[6]) else 0L
    segundo <- if (nzchar(trozos[7])) as.integer(trozos[7]) else 0L
    fraccion <- if (nzchar(trozos[8])) as.numeric(paste0("0.", trozos[8])) else 0
    am_pm <- tolower(gsub("[.[:space:]]", "", trozos[9]))
    if (nzchar(am_pm)) {
      if (hora < 1 || hora > 12) next
      hora <- hora %% 12 + if (startsWith(am_pm, "p")) 12L else 0L
    }
    if (hora > 23 || minuto > 59 || segundo > 59) next
    desplazamiento <- 0
    zona <- trozos[10]
    if (nzchar(zona)) {
      con_zona[i] <- TRUE
      if (!zona %in% c("Z", "z")) {
        digitos <- gsub(":", "", substring(zona, 2))
        zh <- as.integer(substring(digitos, 1, 2))
        zm <- as.integer(substring(digitos, 3, 4))
        if (zm > 59 || zh > 14 || (zh == 14 && zm > 0)) {
          con_zona[i] <- FALSE; next
        }
        desplazamiento <- (zh * 3600 + zm * 60) *
          if (startsWith(zona, "-")) -1 else 1
      }
    }
    base <- as.numeric(as.POSIXct(
      sprintf("%04d-%02d-%02d %02d:%02d:%02d", anio, mes, dia, hora, minuto, segundo),
      tz = "UTC"))
    segundos[i] <- base + fraccion - desplazamiento
  }
  list(segundos = segundos, con_zona = con_zona)
}
.minutos_duracion <- function(x) {
  # Duración a minutos: «7:30», «30:15», «-1:30», «7h 30min», «90 min».
  texto <- trimws(as.character(x)); texto[is.na(texto)] <- ""
  salida <- rep(NA_real_, length(texto))
  patron <- "^([+-])?([0-9]+):([0-5][0-9])(?::([0-5][0-9])(?:\\.([0-9]+))?)?$"
  for (i in seq_along(texto)) {
    trozos <- regmatches(texto[i], regexec(patron, texto[i]))[[1]]
    if (length(trozos) == 6) {
      total <- as.numeric(trozos[3]) * 60 + as.numeric(trozos[4]) +
        (if (nzchar(trozos[5])) as.numeric(trozos[5]) else 0) / 60 +
        (if (nzchar(trozos[6])) as.numeric(paste0("0.", trozos[6])) else 0) / 60
      salida[i] <- if (trozos[2] == "-") -total else total
      next
    }
    limpio <- tolower(texto[i])
    patron_hm <- paste0(
      "^([+-])?[[:space:]]*",
      "(?:([0-9]+(?:[.,][0-9]+)?)[[:space:]]*h(?:oras?)?)?[[:space:]]*",
      "(?:([0-9]+(?:[.,][0-9]+)?)[[:space:]]*min(?:utos?)?)?[[:space:]]*",
      "(?:([0-9]+(?:[.,][0-9]+)?)[[:space:]]*s(?:egundos?)?)?$")
    trozos <- regmatches(limpio, regexec(patron_hm, limpio))[[1]]
    if (length(trozos) == 5 && any(nzchar(trozos[3:5]))) {
      parte <- function(v) if (nzchar(v)) as.numeric(sub(",", ".", v, fixed = TRUE)) else 0
      total <- parte(trozos[3]) * 60 + parte(trozos[4]) + parte(trozos[5]) / 60
      salida[i] <- if (trozos[2] == "-") -total else total
    }
  }
  salida
}
.segundos_hora <- function(x) {
  texto <- trimws(as.character(x)); texto[is.na(texto)] <- ""
  salida <- rep(NA_real_, length(texto))
  patron <- paste0(
    "^([0-9]{1,2}):([0-9]{2})(?::([0-9]{2})(?:\\.([0-9]+))?)?",
    "[[:space:]]*(a\\.?[[:space:]]?m\\.?|p\\.?[[:space:]]?m\\.?|am|pm)?$")
  for (i in seq_along(texto)) {
    trozos <- regmatches(texto[i], regexec(patron, texto[i],
                                           ignore.case = TRUE))[[1]]
    if (length(trozos) != 6) next
    hora <- as.integer(trozos[2]); minuto <- as.integer(trozos[3])
    segundo <- if (nzchar(trozos[4])) as.integer(trozos[4]) else 0L
    fraccion <- if (nzchar(trozos[5])) as.numeric(paste0("0.", trozos[5])) else 0
    am_pm <- tolower(gsub("[.[:space:]]", "", trozos[6]))
    if (nzchar(am_pm)) {
      if (hora < 1 || hora > 12) next
      hora <- hora %% 12 + if (startsWith(am_pm, "p")) 12L else 0L
    }
    if (hora > 23 || minuto > 59 || segundo > 59) next
    salida[i] <- hora * 3600 + minuto * 60 + segundo + fraccion
  }
  salida
}
.tipo_auto <- function(x) {
  texto <- trimws(as.character(x)); texto[is.na(texto)] <- ""
  con_valor <- texto[nzchar(texto)]
  if (!length(con_valor)) return("texto")
  if (all(!is.na(.clave_fecha(con_valor)))) return("fecha")
  if (all(!is.na(.parse_momento(con_valor)$segundos)) &&
      any(grepl("[0-9]:[0-9]{2}", con_valor))) return("fecha_hora")
  if (all(grepl("%[[:space:]]*$", con_valor)) &&
      all(!is.na(.numero(sub("%[[:space:]]*$", "", con_valor))))) {
    return("porcentaje")
  }
  if (all(grepl("^[+-]?[0-9]+:[0-5][0-9](:[0-5][0-9])?$", con_valor))) {
    return("duracion")
  }
  numeros <- .numero(con_valor)
  if (all(!is.na(numeros)) &&
      any(grepl("[.,][0-9]|€|\\$|£|%|[0-9][eE][+-]?[0-9]|^\\(", con_valor))) {
    return("numero")
  }
  "texto"
}
.numero_tipo <- function(x, tipo = "auto") {
  # Número según su tipo: porcentaje en puntos («28,5 %» es 28,5) y
  # duración en minutos («7:30» es 450), como lo lee la pieza.
  if (is.numeric(x)) return(as.numeric(x))
  if (identical(tipo, "auto")) tipo <- .tipo_auto(x)
  if (identical(tipo, "porcentaje")) {
    return(.numero(sub("%[[:space:]]*$", "", trimws(as.character(x)))))
  }
  if (identical(tipo, "duracion")) return(.minutos_duracion(x))
  .numero(x)
}
.clave_canonica <- function(x, tipo = "auto") {
  if (is.logical(x) && tipo %in% c("si_no", "auto")) {
    return(ifelse(is.na(x), NA_character_, ifelse(x, "si_no:si", "si_no:no")))
  }
  texto <- as.character(x)
  limpio <- trimws(texto); limpio[is.na(limpio)] <- ""
  vacio <- !nzchar(limpio)
  if (identical(tipo, "auto")) tipo <- .tipo_auto(x)
  clave <- paste0("texto:", texto)
  if (tipo == "fecha") {
    fecha <- .clave_fecha(limpio)
    clave <- ifelse(is.na(fecha), paste0("texto:", limpio), paste0("fecha:", fecha))
  } else if (tipo == "fecha_hora") {
    momento <- .parse_momento(limpio)
    clave <- ifelse(
      is.na(momento$segundos), paste0("texto:", limpio),
      paste0(ifelse(momento$con_zona, "momento:", "momento_sin_zona:"),
             sprintf("%.6f", momento$segundos)))
  } else if (tipo == "hora") {
    segundos <- .segundos_hora(limpio)
    clave <- ifelse(is.na(segundos), paste0("texto:", limpio),
                    paste0("hora:", sprintf("%.6f", segundos)))
  } else if (tipo %in% c("entero", "numero", "porcentaje", "duracion")) {
    numero <- .numero_tipo(x, tipo)
    numero[!is.na(numero) & numero == 0] <- 0
    clave <- ifelse(is.na(numero), paste0("texto:", limpio),
                    paste0("numero:", sprintf("%.15g", numero)))
  } else if (tipo == "si_no") {
    bajo <- tolower(limpio)
    bajo <- gsub("á", "a", bajo, fixed = TRUE)
    bajo <- gsub("é", "e", bajo, fixed = TRUE)
    bajo <- gsub("í", "i", bajo, fixed = TRUE)
    bajo <- gsub("ó", "o", bajo, fixed = TRUE)
    bajo <- gsub("ú", "u", bajo, fixed = TRUE)
    clave <- ifelse(bajo %in% c("si", "true"), "si_no:si",
             ifelse(bajo %in% c("no", "false"), "si_no:no",
                    paste0("texto:", limpio)))
  } else if (tipo == "email") {
    clave <- paste0("email:", tolower(limpio))
  } else if (tipo == "url") {
    clave <- sub("^([A-Za-z][A-Za-z0-9+.-]*://)([^/]*)", "\\1\\2", limpio)
    trozos <- regmatches(clave, regexec("^([A-Za-z][A-Za-z0-9+.-]*://)([^/]*)(.*)$", clave))
    clave <- vapply(trozos, function(t) {
      if (length(t) == 4) paste0("url:", tolower(t[2]), tolower(t[3]), t[4])
      else paste0("texto:", t[1])
    }, character(1))
  }
  clave[vacio] <- NA_character_
  clave
}
.etiqueta_canonica <- function(x, tipo = "auto") {
  etiquetas <- etiquetar_grupo(x)
  claves <- .clave_canonica(x, tipo)
  claves[is.na(claves)] <- "vacio"
  etiquetas[match(claves, claves)]
}
.comparable <- function(x, tipo = "auto") {
  # Valor ordenable según su tipo para mayor/menor: instante, fecha,
  # hora o número; NA si no encaja (queda fuera y se cuenta).
  if (identical(tipo, "auto")) tipo <- .tipo_auto(x)
  if (tipo == "fecha_hora") return(.parse_momento(x)$segundos)
  if (tipo == "fecha") {
    return(as.numeric(suppressWarnings(as.Date(.clave_fecha(x)))))
  }
  if (tipo == "hora") return(.segundos_hora(x))
  .numero_tipo(x, tipo)
}
"""
)


def _codigo_r_resumir_detectar(pieza: PiezaBanco) -> str:
    """Código R generado de resumir/detectar: el cálculo de la pieza.

    Entra «datos» (y «datos_2» en las de dos tablas, para seguir en
    RStudio) y sale «resultado», con las columnas configuradas en la
    pieza escritas tal cual.
    """
    p = pieza.parametros

    def col(clave: str, defecto: str = "columna") -> str:
        return _r_texto(str(p.get(clave) or defecto))

    def cols(clave: str) -> str:
        nombres = _columnas_param(pieza, clave)
        return "c(" + ", ".join(_r_texto(nombre) for nombre in nombres) + ")"

    def num(clave: str, defecto: float) -> str:
        try:
            return repr(float(str(p.get(clave, defecto)).replace(",", ".")))
        except ValueError:
            return repr(defecto)

    def grupo_r(clave: str, nombre: str = "grupo") -> str:
        nombres = _columnas_param(pieza, clave)
        if not nombres:
            return f'{nombre} <- factor(rep("todas", nrow(datos)))\n'
        return (
            f"{nombre} <- interaction(datos[{cols(clave)}], drop = TRUE)\n"
        )

    tipo = pieza.tipo
    if tipo == "repartir_total":
        total = (
            f"datos[[{col('columna_total')}]]"
            if str(p.get("origen_total") or "fijo") == "columna"
            else num("total_fijo", 0)
        )
        nombre_parte = str(p.get("nombre_parte") or "parte del total")
        return (
            "# Repartir un total según el peso de cada fila, por grupo.\n"
            + grupo_r("columnas_grupo")
            + f"peso <- as.numeric(datos[[{col('columna_peso')}]])\n"
            f"total <- {total}\n"
            "parte <- total * peso / ave(peso, grupo, FUN = sum)\n"
            "resultado <- datos\n"
            f"resultado[[{_r_texto(nombre_parte)}]] <- parte\n"
            f"resultado[[{_r_texto(nombre_parte + ' (%)')}]] <-\n"
            "  100 * peso / ave(peso, grupo, FUN = sum)\n"
        )
    if tipo == "consumo_entre_lecturas":
        return (
            "# Consumo entre lecturas: esta lectura menos la anterior\n"
            "# de su contador, ordenado por fecha.\n"
            + grupo_r("columnas_grupo")
            + f"orden <- order(grupo, as.Date(datos[[{col('columna_fecha')}]]))\n"
            "d <- datos[orden, ]\n"
            f"lectura <- as.numeric(d[[{col('columna_lectura')}]])\n"
            "consumo <- ave(lectura, grupo[orden],\n"
            "               FUN = function(x) c(NA, diff(x)))\n"
            "resultado <- d\n"
            "resultado[[\"consumo del periodo\"]] <- consumo\n"
        )
    if tipo == "acumulado_media_movil":
        ventana = int(float(num("ventana_n", 3)))
        return (
            "# Acumulado, media de la ventana reciente y variación,\n"
            "# por grupo y ordenado por fecha.\n"
            + grupo_r("columnas_grupo")
            + f"orden <- order(grupo, as.Date(datos[[{col('columna_fecha')}]]))\n"
            "d <- datos[orden, ]\n"
            f"valor <- as.numeric(d[[{col('columna_valor')}]])\n"
            "resultado <- d\n"
            f"resultado[[{_r_texto('acumulado de ' + str(p.get('columna_valor') or 'valor'))}]] <-\n"
            "  ave(valor, grupo[orden], FUN = cumsum)\n"
            f"ventana <- {ventana}\n"
            "media_movil <- ave(valor, grupo[orden], FUN = function(x)\n"
            "  sapply(seq_along(x), function(i)\n"
            "    mean(x[max(1, i - ventana + 1):i])))\n"
            "resultado[[\"media de la ventana\"]] <- media_movil\n"
            "variacion <- ave(valor, grupo[orden],\n"
            "                 FUN = function(x) c(NA, diff(x)))\n"
            "resultado[[\"variación desde la fila anterior\"]] <- variacion\n"
        )
    if tipo == "historico_cambios":
        return (
            "# Histórico: una fila por versión de cada clave; una foto\n"
            "# sin cambios en lo vigilado no abre versión nueva.\n"
            f"clave <- interaction(datos[{cols('columnas_clave')}], drop = TRUE)\n"
            f"fecha <- as.Date(datos[[{col('columna_fecha')}]])\n"
            "d <- datos[order(clave, fecha), ]\n"
            f"vigilar <- {cols('columnas_vigilar')}\n"
            "if (length(vigilar) == 0) vigilar <- setdiff(names(d),\n"
            f"  c({cols('columnas_clave')}, {col('columna_fecha')}))\n"
            "huella <- apply(d[vigilar], 1, paste, collapse = \"|\")\n"
            "nueva <- !duplicated(data.frame(clave = clave[order(clave, fecha)],\n"
            "                               huella = huella))\n"
            "# Versiones: la primera de cada clave y cada cambio.\n"
            "resultado <- d[nueva, ]\n"
        )
    if tipo == "detectar_solapes":
        return (
            "# Solapes: filas del mismo grupo que se pisan en el tiempo.\n"
            "# Tocarse en un extremo no cuenta como solape.\n"
            + grupo_r("columnas_grupo")
            + f"inicio <- as.Date(datos[[{col('columna_inicio')}]])\n"
            f"fin <- as.Date(datos[[{col('columna_fin', 'fin')}]])\n"
            "n <- nrow(datos)\n"
            "solapes <- integer(n)\n"
            "for (i in seq_len(n)) for (j in seq_len(n)) {\n"
            "  if (i != j && grupo[i] == grupo[j] &&\n"
            "      inicio[i] < fin[j] && inicio[j] < fin[i])\n"
            "    solapes[i] <- solapes[i] + 1\n"
            "}\n"
            "resultado <- datos\n"
            "resultado[[\"nº de solapes\"]] <- solapes\n"
        )
    if tipo == "organigrama_categorias":
        return (
            "# Niveles y totales de una jerarquía: ruta, nivel y suma\n"
            "# de todo lo que cuelga de cada persona o categoría.\n"
            f"nombre <- as.character(datos[[{col('columna_nombre')}]])\n"
            f"padre <- as.character(datos[[{col('columna_padre')}]])\n"
            f"valor <- as.numeric(datos[[{col('columna_valor', 'valor')}]])\n"
            "nivel_de <- function(x) {\n"
            "  nivel <- 1\n"
            "  while (!is.na(padre[match(x, nombre)]) &&\n"
            "         padre[match(x, nombre)] != \"\") {\n"
            "    x <- padre[match(x, nombre)]; nivel <- nivel + 1\n"
            "  }\n"
            "  nivel\n"
            "}\n"
            "resultado <- datos\n"
            "resultado$nivel <- sapply(nombre, nivel_de)\n"
            "suma_equipo <- function(x) {\n"
            "  hijos <- nombre[!is.na(padre) & padre == x]\n"
            "  valor[match(x, nombre)] +\n"
            "    sum(vapply(hijos, suma_equipo, numeric(1)), na.rm = TRUE)\n"
            "}\n"
            "resultado[[\"suma del equipo\"]] <- sapply(nombre, suma_equipo)\n"
        )
    if tipo == "buscar_parecidos":
        return (
            "# Parecidos entre dos tablas: la pareja más parecida de\n"
            "# cada texto, con su parecido en %. «datos» es la tabla\n"
            "# principal y «datos_2» la otra tabla.\n"
            f"principal <- as.character(datos[[{col('columna_principal')}]])\n"
            f"otra <- as.character(datos_2[[{col('columna_secundaria')}]])\n"
            "sin_acentos <- function(x) chartr(\"áéíóúüñÁÉÍÓÚÜÑ\",\n"
            "                                 \"aeiouunAEIOUUN\", x)\n"
            "distancias <- adist(tolower(sin_acentos(principal)),\n"
            "                    tolower(sin_acentos(otra)))\n"
            "mejor <- apply(distancias, 1, which.min)\n"
            "resultado <- datos\n"
            "resultado[[\"candidato propuesto\"]] <- otra[mejor]\n"
            "resultado$parecido <- 100 * (1 - apply(distancias, 1, min) /\n"
            "  pmax(nchar(principal), nchar(otra[mejor])))\n"
        )
    if tipo == "coste_receta_producto":
        return (
            "# Coste de una receta o producto: suma todo lo que cuelga\n"
            "# de él. «datos» dice qué lleva cada cosa (padre, hijo,\n"
            "# cantidad) y «datos_2» trae los artículos con su precio.\n"
            f"padre <- as.character(datos[[{col('columna_padre')}]])\n"
            f"hijo <- as.character(datos[[{col('columna_hijo')}]])\n"
            f"cantidad <- as.numeric(datos[[{col('columna_cantidad', 'cantidad')}]])\n"
            f"articulo <- as.character(datos_2[[{col('columna_articulo_secundaria')}]])\n"
            f"precio <- as.numeric(datos_2[[{col('columna_precio_secundaria', 'precio')}]])\n"
            "coste_de <- function(x, profundidad = 0) {\n"
            "  if (profundidad > 20) stop(\"Receta demasiado profunda o circular.\")\n"
            "  filas <- which(padre == x)\n"
            "  if (length(filas) == 0)\n"
            "    return(precio[match(x, articulo)])\n"
            "  sum(cantidad[filas] * sapply(hijo[filas], coste_de,\n"
            "                               profundidad + 1))\n"
            "}\n"
            "productos <- setdiff(unique(padre), hijo)\n"
            "resultado <- data.frame(producto = productos,\n"
            "  coste_total = sapply(productos, coste_de))\n"
        )
    if tipo == "necesidades_fabricar_comprar":
        return (
            "# Necesidades de fabricación y compra: explotar la lista\n"
            "# de materiales del pedido y descontar el almacén.\n"
            "# «datos» dice qué lleva cada producto y «datos_2» trae\n"
            "# los artículos con su almacén.\n"
            f"padre <- as.character(datos[[{col('columna_padre')}]])\n"
            f"hijo <- as.character(datos[[{col('columna_hijo')}]])\n"
            f"cantidad <- as.numeric(datos[[{col('columna_cantidad', 'cantidad')}]])\n"
            f"articulo <- as.character(datos_2[[{col('columna_articulo_secundaria')}]])\n"
            f"almacen <- as.numeric(datos_2[[{col('columna_almacen_secundaria', 'almacen')}]])\n"
            "explotar <- function(x, cuanto, profundidad = 0) {\n"
            "  if (profundidad > 20) stop(\"Lista demasiado profunda o circular.\")\n"
            "  filas <- which(padre == x)\n"
            "  if (length(filas) == 0) {\n"
            "    salida <- cuanto; names(salida) <- x; return(salida)\n"
            "  }\n"
            "  partes <- lapply(filas, function(i)\n"
            "    explotar(hijo[i], cuanto * cantidad[i], profundidad + 1))\n"
            "  junto <- unlist(partes)\n"
            "  tapply(junto, names(junto), sum)\n"
            "}\n"
            f"bruta <- explotar({_r_texto(str(p.get('producto') or 'producto'))}, "
            f"{num('cantidad_pedida', 1)})\n"
            "piezas <- names(bruta)\n"
            "en_almacen <- almacen[match(piezas, articulo)]\n"
            "resultado <- data.frame(pieza = piezas,\n"
            "  necesidad_bruta = as.numeric(bruta), en_almacen = en_almacen,\n"
            "  a_comprar = pmax(as.numeric(bruta) - en_almacen, 0))\n"

        )
    if tipo == "ranking_top_n":
        cantidad = int(float(num("cantidad", 10)))
        decreciente = str(p.get("sentido") or "mayores") == "mayores"
        return (
            "# Ranking por grupo y primeros N puestos, con empates\n"
            "# dentro del corte.\n"
            + grupo_r("columnas_grupo")
            + f"valor <- as.numeric(datos[[{col('columna_valor')}]])\n"
            "puesto <- ave(valor, grupo, FUN = function(x)\n"
            f"  rank({' -x' if decreciente else 'x'}, ties.method = \"min\"))\n"
            "resultado <- datos[puesto <= " + str(cantidad) + ", ]\n"
            "resultado$puesto <- puesto[puesto <= " + str(cantidad) + "]\n"
            "resultado <- resultado[order(grupo[puesto <= " + str(cantidad) +
            "], resultado$puesto), ]\n"
        )
    if tipo == "duplicados_estadisticos":
        return (
            "# Duplicados probables: misma clave y valor parecido\n"
            "# dentro de la tolerancia. No se borra nada.\n"
            f"clave <- interaction(datos[{cols('columnas_clave')}], drop = TRUE)\n"
            f"valor <- as.numeric(datos[[{col('columna_valor')}]])\n"
            f"tolerancia <- {num('tolerancia', 5)} / 100\n"
            "grupo <- rep(NA_character_, nrow(datos))\n"
            "contador <- 0\n"
            "for (k in unique(clave)) {\n"
            "  filas <- which(clave == k)\n"
            "  filas <- filas[order(valor[filas])]\n"
            "  actual <- filas[1]\n"
            "  for (i in filas[-1]) {\n"
            "    if (abs(valor[i] - valor[actual[1]]) <=\n"
            "        tolerancia * max(abs(valor[i]), abs(valor[actual[1]]))) {\n"
            "      actual <- c(actual, i)\n"
            "    } else {\n"
            "      if (length(actual) > 1) {\n"
            "        contador <- contador + 1\n"
            "        grupo[actual] <- paste0(\"D\", contador)\n"
            "      }\n"
            "      actual <- i\n"
            "    }\n"
            "  }\n"
            "  if (length(actual) > 1) {\n"
            "    contador <- contador + 1\n"
            "    grupo[actual] <- paste0(\"D\", contador)\n"
            "  }\n"
            "}\n"
            "resultado <- datos\n"
            "resultado[[\"grupo de duplicados\"]] <- grupo\n"
        )
    if tipo == "huecos_ausencia":
        return (
            "# Huecos por columna: cuántos vacíos, qué parte es y el\n"
            "# patrón en llano.\n"
            f"columnas <- {cols('columnas')}\n"
            "if (length(columnas) == 0) columnas <- names(datos)\n"
            "resultado <- data.frame(columna = character(), filas = integer(),\n"
            "                        vacios = integer(), porcentaje = numeric())\n"
            "for (nombre in columnas) {\n"
            "  vacios <- sum(is.na(datos[[nombre]]) | datos[[nombre]] == \"\")\n"
            "  resultado <- rbind(resultado, data.frame(\n"
            "    columna = nombre, filas = nrow(datos), vacios = vacios,\n"
            "    porcentaje = 100 * vacios / nrow(datos)))\n"
            "}\n"
        )
    if tipo == "cambios_bruscos":
        return (
            "# Cambios bruscos: variación contra la fila anterior del\n"
            "# grupo; brusco si alcanza el umbral en %.\n"
            + grupo_r("columnas_grupo")
            + f"orden <- order(grupo, as.Date(datos[[{col('columna_tiempo')}]]))\n"
            "d <- datos[orden, ]\n"
            f"valor <- as.numeric(d[[{col('columna_valor')}]])\n"
            "variacion <- ave(valor, grupo[orden],\n"
            "                 FUN = function(x) c(NA, diff(x)))\n"
            "anterior <- ave(valor, grupo[orden],\n"
            "                FUN = function(x) c(NA, head(x, -1)))\n"
            "porcentaje <- 100 * variacion / anterior\n"
            "resultado <- d\n"
            "resultado[[\"variación\"]] <- variacion\n"
            "resultado[[\"variación (%)\"]] <- porcentaje\n"
            f"resultado[[\"cambio brusco\"]] <- ifelse(!is.na(porcentaje) & abs(porcentaje) >= {num('umbral', 50)}, \"sí\", \"no\")\n"
        )
    if tipo == "comparar_cantidades":
        claves = _columnas_param(pieza, "columnas_clave")
        if claves:
            union = (
                "# Comparar esperado y real con dos tablas: «datos» trae\n"
                "# lo esperado y «datos_2» lo real, emparejadas por la clave.\n"
                f"resultado <- merge(datos, datos_2[, c({cols('columnas_clave')}, "
                f"{col('columna_real')})], by = {cols('columnas_clave')}, "
                "all.x = TRUE, sort = FALSE)\n"
            )
        else:
            union = (
                "# Comparar esperado y real en la misma tabla.\n"
                "resultado <- datos\n"
            )
        return (
            union
            + f"esperado <- as.numeric(resultado[[{col('columna_esperada')}]])\n"
            f"real <- as.numeric(resultado[[{col('columna_real')}]])\n"
            "resultado$diferencia <- real - esperado\n"
            "resultado[[\"diferencia %\"]] <- ifelse(esperado == 0, NA,\n"
            "  100 * (real - esperado) / abs(esperado))\n"
            f"tolerancia <- {num('tolerancia_centimos', 1)} / 100\n"
            f"tolerancia_pct <- {num('tolerancia_porcentaje', 0)}\n"
            "dentro <- abs(resultado$diferencia) <= tolerancia |\n"
            "  abs(resultado$diferencia) <= tolerancia_pct / 100 * abs(esperado)\n"
            "resultado[[\"estado del arqueo\"]] <- ifelse(\n"
            "  resultado$diferencia == 0, \"cuadra\",\n"
            "  ifelse(dentro, \"cuadra con diferencia de redondeo\", \"no cuadra\"))\n"
        )
    if tipo == "calcular_fechas":
        operacion = str(p.get("operacion") or "sumar_dias")
        cantidad = int(float(num("cantidad", 30)))
        nombre_nueva = str(p.get("nueva_columna") or "fecha calculada")
        base = (
            "# Calcular con fechas: la columna nueva según la operación.\n"
            f"fecha <- as.Date(datos[[{col('columna')}]])\n"
            "resultado <- datos\n"
        )
        if operacion == "dias_entre":
            cuerpo = (
                f"hasta <- as.Date(datos[[{col('columna_hasta', 'fecha_hasta')}]])\n"
                f"resultado[[{_r_texto(nombre_nueva)}]] <- as.integer(hasta - fecha)\n"
            )
        elif operacion == "dias_hasta_hoy":
            # Hoy escrito al generar el código (Europe/Madrid, como la
            # pieza): el código tocado no lee el reloj del sistema.
            hoy = datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
            cuerpo = (
                f"# Hoy al generar este código: {hoy}. Cámbialo si lo\n"
                "# ejecutas otro día.\n"
                f"resultado[[{_r_texto(nombre_nueva)}]] <-\n"
                f"  as.integer(as.Date({_r_texto(hoy)}) - fecha)\n"
            )
        elif operacion == "fin_de_mes":
            cuerpo = (
                "primer_dia <- as.Date(format(fecha, \"%Y-%m-01\"))\n"
                f"resultado[[{_r_texto(nombre_nueva)}]] <-\n"
                "  seq(primer_dia, by = \"month\", length.out = 2)[2] - 1\n"
            )
        elif operacion == "restar_dias":
            cuerpo = (
                f"resultado[[{_r_texto(nombre_nueva)}]] <- fecha - {cantidad}\n"
            )
        else:
            cuerpo = (
                f"resultado[[{_r_texto(nombre_nueva)}]] <- fecha + {cantidad}\n"
            )
        return base + cuerpo
    if tipo == "vencimientos_caducidades":
        referencia = str(p.get("fecha_referencia") or "").strip()
        hoy = datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
        fecha_ref = (
            f"as.Date({_r_texto(referencia)}, format = \"%d/%m/%Y\")"
            if referencia
            else f"as.Date({_r_texto(hoy)})  # hoy al generar este código"
        )
        return (
            "# Días hasta el vencimiento y su estado, por urgencia.\n"
            f"vencimiento <- as.Date(datos[[{col('columna')}]])\n"
            f"referencia <- {fecha_ref}\n"
            "resultado <- datos\n"
            "resultado[[\"días restantes\"]] <-\n"
            "  as.integer(vencimiento - referencia)\n"
            "dias <- resultado[[\"días restantes\"]]\n"
            "resultado[[\"estado del vencimiento\"]] <- ifelse(is.na(dias),\n"
            "  \"sin fecha\", ifelse(dias < 0, \"vencido\",\n"
            "  ifelse(dias == 0, \"vence hoy\",\n"
            f"  ifelse(dias <= {num('umbral_urgente', 7)}, \"vence muy pronto\",\n"
            f"  ifelse(dias <= {num('umbral_proximo', 30)}, \"próximo\", "
            "\"vigente\")))))\n"
            "resultado <- resultado[order(resultado[[\"días restantes\"]],\n"
            "                             na.last = TRUE), ]\n"
        )
    if tipo == "segmentar_por_valor":
        metodo = str(p.get("metodo") or "cuantiles")
        if metodo == "cortes":
            crudo = str(p.get("cortes") or "")
            cortes = [
                trozo.strip()
                for trozo in crudo.replace(";", ",").split(",")
                if trozo.strip()
            ]
            linea_cortes = "cortes <- c(" + ", ".join(cortes or ["0"]) + ")\n"
        else:
            numero = int(float(num("numero_segmentos", 3)))
            linea_cortes = (
                f"cortes <- quantile(valor, probs = seq_len({numero - 1}) / {numero},\n"
                "                   na.rm = TRUE, names = FALSE)\n"
            )
        return (
            "# Segmentar por valor: cada fila en su segmento según los\n"
            "# cortes; un valor justo en un corte queda en el de abajo.\n"
            f"valor <- as.numeric(datos[[{col('columna_valor')}]])\n"
            + linea_cortes
            + "resultado <- datos\n"
            "resultado$segmento <- cut(valor, breaks = c(-Inf, cortes, Inf),\n"
            "                          right = TRUE, labels = FALSE)\n"
        )
    if tipo == "segmentar_por_comportamiento":
        return (
            "# Segmentar por comportamiento: media de la primera mitad\n"
            "# de filas de cada grupo contra la de la segunda, en orden\n"
            "# de fecha. Crece o cae si la variación alcanza el umbral.\n"
            + grupo_r("columnas_grupo")
            + f"orden <- order(grupo, as.Date(datos[[{col('columna_fecha')}]]))\n"
            "d <- datos[orden, ]\n"
            f"valor <- as.numeric(d[[{col('columna_valor')}]])\n"
            "comportamiento <- function(x) {\n"
            "  if (length(x) < 2) return(c(NA, NA, NA))\n"
            "  mitad <- floor(length(x) / 2)\n"
            "  primera <- mean(x[seq_len(mitad)])\n"
            "  segunda <- mean(x[(mitad + 1):length(x)])\n"
            "  c(primera, segunda, 100 * (segunda - primera) / abs(primera))\n"
            "}\n"
            "medias <- t(vapply(split(valor, grupo[orden]), comportamiento,\n"
            "                   numeric(3)))\n"
            "resultado <- data.frame(grupo = rownames(medias),\n"
            "  media_primera_mitad = medias[, 1],\n"
            "  media_segunda_mitad = medias[, 2],\n"
            "  variacion = medias[, 3], row.names = NULL)\n"
            f"resultado$segmento <- ifelse(is.na(resultado$variacion),\n"
            "  \"sin datos suficientes\",\n"
            f"  ifelse(resultado$variacion >= {num('umbral', 20)}, \"crece\",\n"
            f"  ifelse(resultado$variacion <= -{num('umbral', 20)}, \"cae\",\n"
            "         \"se mantiene\")))\n"
        )
    if tipo == "extraer_patrones":
        patron = str(p.get("patron") or "correo")
        if patron == "propio":
            expresion = str(p.get("patron_propio") or "patron")
        else:
            expresion = _PATRONES_TEXTO.get(patron, _PATRONES_TEXTO["correo"])[0]
        nombre = str(p.get("nombre_columna") or "patrón extraído")
        return (
            "# Extraer patrones de un texto: la primera coincidencia de\n"
            "# cada texto y cuántas hay. El texto original no se toca.\n"
            f"texto <- as.character(datos[[{col('columna_texto')}]])\n"
            f"patron <- {_r_texto(expresion)}\n"
            "coincidencias <- regmatches(texto, gregexpr(patron, texto,\n"
            "                                            perl = TRUE))\n"
            "resultado <- datos\n"
            f"resultado[[{_r_texto(nombre)}]] <- vapply(coincidencias,\n"
            "  function(x) if (length(x) == 0 || x[1] == \"\") NA_character_\n"
            "              else x[1], character(1))\n"
            "resultado[[\"nº de coincidencias\"]] <- vapply(coincidencias,\n"
            "  function(x) if (length(x) == 1 && x[1] == \"\") 0L\n"
            "              else length(x), integer(1))\n"
        )
    return "resultado <- datos\n"
