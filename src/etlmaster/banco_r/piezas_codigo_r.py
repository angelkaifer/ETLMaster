"""Parámetros y código R de las piezas estadísticas."""

import json
import math
from string import Template
from typing import Any

from .piezas_catalogo import CATALOGO_ESTADISTICO, COMODINES_ESTADISTICOS, VARIANTES_ESTADISTICAS

_TODAS = CATALOGO_ESTADISTICO + VARIANTES_ESTADISTICAS + COMODINES_ESTADISTICOS
_POR_ID = {entrada["id"]: entrada for entrada in _TODAS}
# El hueco sin prefijo también vale: "anova" -> "variante_anova".
_ALIAS = {}
for _e in _TODAS:
    for _prefijo in ("variante_", "comodin_"):
        if _e["id"].startswith(_prefijo):
            _ALIAS[_e["id"][len(_prefijo) :]] = _e["id"]


def entrada_estadistica(tipo: str) -> dict[str, Any]:
    """Entrada del catálogo de un tipo (id o hueco sin prefijo).

    Raises:
        TypeError: si ``tipo`` no es un texto.
        ValueError: si no es ninguna pieza, variante ni comodín.
    """
    if not isinstance(tipo, str):
        raise TypeError(f"«tipo» debe ser un texto; se ha recibido {type(tipo).__name__}.")
    clave = tipo.strip()
    entrada = _POR_ID.get(clave) or _POR_ID.get(_ALIAS.get(clave, ""))
    if entrada is None:
        conocidos = ", ".join(sorted(_POR_ID))
        raise ValueError(f"«{tipo}» no es una pieza ni variante del banco. Hay: {conocidos}.")
    return entrada


# -- Parámetros: defectos declarados y validación de tipos ----------------


def _numero_de(valor: Any, campo: dict) -> float:
    if isinstance(valor, bool):
        raise TypeError(f"«{campo['etiqueta']}» debe ser un número, no sí/no.")
    if isinstance(valor, str):
        texto = valor.strip().replace(" ", "")
        if "," in texto and "." in texto:
            texto = texto.replace(".", "").replace(",", ".")
        elif "," in texto:
            texto = texto.replace(",", ".")
        try:
            valor = float(texto)
        except ValueError:
            raise ValueError(
                f"«{campo['etiqueta']}» debe ser un número; se ha recibido «{valor}»."
            ) from None
    if not isinstance(valor, int | float):
        raise TypeError(
            f"«{campo['etiqueta']}» debe ser un número; se ha recibido {type(valor).__name__}."
        )
    numero = float(valor)
    if not math.isfinite(numero):
        raise ValueError(f"«{campo['etiqueta']}» debe ser un número finito.")
    if campo.get("entero") and numero != int(numero):
        raise ValueError(
            f"«{campo['etiqueta']}» debe ser un número entero; se ha recibido {numero:g}."
        )
    minimo, maximo = campo.get("minimo"), campo.get("maximo")
    if minimo is not None and (
        numero < minimo or (campo.get("minimo_exclusivo") and numero == minimo)
    ):
        raise ValueError(f"«{campo['etiqueta']}» debe ser mayor que {minimo:g}; es {numero:g}.")
    if maximo is not None and (
        numero > maximo or (campo.get("maximo_exclusivo") and numero == maximo)
    ):
        raise ValueError(f"«{campo['etiqueta']}» debe ser menor que {maximo:g}; es {numero:g}.")
    return numero


def _resolver_parametros(
    entrada: dict, parametros: dict | None, *, estricto: bool
) -> dict[str, Any]:
    """Parámetros con defectos aplicados y tipos validados.

    Con ``estricto=False`` (generar código) lo requerido que falta queda
    ``None`` y el código lleva marcador comentado; con ``estricto=True``
    (ejecutar) falta lo requerido y se levanta ``ValueError`` en llano.
    """
    if parametros is None:
        parametros = {}
    if not isinstance(parametros, dict):
        raise TypeError(
            f"«parametros» debe ser un diccionario; se ha recibido {type(parametros).__name__}."
        )
    campos = {campo["clave"]: campo for campo in entrada["campos"]}
    desconocidas = sorted(set(parametros) - set(campos) - {"semilla", "codigo_r_editado"})
    if desconocidas:
        raise ValueError(
            f"Parámetros que «{entrada['titulo']}» no tiene: {', '.join(desconocidas)}."
        )
    resueltos: dict[str, Any] = {}
    for clave, campo in campos.items():
        valor = parametros.get(clave, campo["defecto"])
        tipo = campo["tipo"]
        if tipo == "columna":
            if valor is not None and not isinstance(valor, str):
                raise TypeError(f"«{campo['etiqueta']}» debe ser el nombre de una columna.")
            valor = valor.strip() if isinstance(valor, str) and valor.strip() else None
        elif tipo == "columnas":
            if valor is None:
                valor = []
            elif isinstance(valor, str):
                valor = [valor]
            elif isinstance(valor, list | tuple):
                valor = list(valor)
            else:
                raise TypeError(f"«{campo['etiqueta']}» debe ser una lista de columnas.")
            limpias = []
            for nombre in valor:
                if not isinstance(nombre, str) or not nombre.strip():
                    raise TypeError(f"«{campo['etiqueta']}» solo admite nombres de columna.")
                if nombre.strip() not in limpias:
                    limpias.append(nombre.strip())
            valor = limpias
            if estricto and len(valor) < campo.get("minimo", 1):
                raise ValueError(
                    f"«{campo['etiqueta']}» necesita al menos "
                    f"{campo.get('minimo', 1)} columna(s) elegida(s) en «{entrada['titulo']}»."
                )
        elif tipo == "numero":
            if valor is not None and not (isinstance(valor, str) and not valor.strip()):
                valor = _numero_de(valor, campo)
            else:
                valor = None
        elif tipo == "texto":
            if valor is None:
                valor = None
            elif isinstance(valor, bool):
                valor = "sí" if valor else "no"
            elif isinstance(valor, int | float):
                valor = str(valor)
            elif isinstance(valor, str):
                valor = valor.strip() or None
            else:
                raise TypeError(f"«{campo['etiqueta']}» debe ser un texto.")
        elif tipo == "seleccion" and valor not in campo["opciones"]:
            opciones = ", ".join(f"«{opcion}»" for opcion in campo["opciones"])
            raise ValueError(f"«{campo['etiqueta']}» debe ser una de estas opciones: {opciones}.")
        if estricto and campo["requerido"] and valor is None:
            raise ValueError(
                f"Falta «{campo['etiqueta']}» en «{entrada['titulo']}»: "
                "sin eso no hay resultado, y no se inventa un valor."
            )
        resueltos[clave] = valor
    return resueltos


def _validar_semilla(semilla: Any) -> int:
    if isinstance(semilla, bool) or not isinstance(semilla, int):
        raise TypeError(
            f"«semilla» debe ser un número entero; se ha recibido {type(semilla).__name__}."
        )
    if not 0 <= semilla <= 2**31 - 1:
        raise ValueError(f"«semilla» debe estar entre 0 y {2**31 - 1}; es {semilla}.")
    return semilla


# -- Literales R escapados -------------------------------------------------


def _r_texto(valor: Any) -> str:
    return json.dumps(str(valor), ensure_ascii=False)


def _columna_r(parametros: dict, clave: str) -> str:
    nombre = parametros.get(clave)
    if not nombre:  # marcador de plantilla: se elige en la pieza
        nombre = clave.removeprefix("columna_").removeprefix("columnas_") or "columna"
    return _r_texto(nombre)


def _columnas_r(parametros: dict, clave: str, minimo: int = 1) -> str:
    nombres = parametros.get(clave) or [f"columna_{i}" for i in range(1, minimo + 1)]
    return "c(" + ", ".join(_r_texto(nombre) for nombre in nombres) + ")"


def _numero_r(parametros: dict, clave: str) -> str:
    valor = parametros.get(clave)
    if valor is None:  # lo pone la persona; NA honesto, no un invento
        return "NA_real_"
    return repr(float(valor))


def _texto_r(parametros: dict, clave: str) -> str:
    return _r_texto(parametros.get(clave) or "")


# Escrituras del sí/no que son el mismo valor (las de tipos._SI/_NO):
# «Sí», «SI», «si» y «true» cuentan como un solo «sí» en la validación
# y en el R generado; sin canonicalizar, una columna sí/no con varias
# escrituras parecía tener 4+ valores y el éxito «sí» no aparecía.
_SI_NO_CANONICO = {"sí": "sí", "si": "sí", "true": "sí", "no": "no", "false": "no"}


def _canon_si_no(texto: str) -> str:
    return _SI_NO_CANONICO.get(texto.strip().casefold(), texto.strip())


def _exito_r(parametros: dict, clave: str) -> str:
    # El valor de éxito también se canonicaliza: si la persona escribe
    # «SI» y los datos traen «sí», en R deben encontrarse.
    return _r_texto(_canon_si_no(str(parametros.get(clave) or "")))


# Número en R con la misma gramática que la pieza (ver tipos.py):
# lo comparten el preludio de la y el código generado del
# banco, para que «123 €» no cuente usado en Python y NA en R.
CODIGO_R_NUMERO = r""".numero <- function(x) {
  # El mismo número que entiende la pieza: «1.234,56», «1,234.56»,
  # «123 €», «€ 123», «1.234,56 EUR», contable «(250,00 €)» negativo,
  # miles «1.250.000» (un solo signo es decimal: «1.234» es 1,234).
  # Como la pieza en Python, «28,5 %» y «7:30» no son un número a
  # secas: en columnas porcentaje/duración viajan ya convertidos a
  # puntos/minutos según su tipo antes de llegar a R.
  # Sin esto, R tiraba esas
  # filas como NA (o fallaba en inglés) y la pieza las contaba usadas.
  if (is.numeric(x)) return(as.numeric(x))
  x <- trimws(as.character(x)); x[is.na(x)] <- ""
  sin_moneda <- function(v) {
    v <- trimws(sub("[$€£¥₹₽]$", "", sub("^[$€£¥₹₽]", "", v)))
    codigos <- paste0("(EUR|USD|GBP|JPY|CHF|MXN|ARS|COP|CLP|PEN|BRL|",
                      "CAD|AUD|CNY|INR|RUB|KRW|TRY|ZAR|PLN|SEK|NOK|",
                      "DKK|CZK|HUF|RON|BGN|ILS|AED|SAR|QAR|KWD)")
    v <- trimws(sub(paste0("(^|[[:space:]])", codigos, "$"), "\\1", v,
                    ignore.case = TRUE))
    trimws(sub(paste0("^", codigos, "([[:space:]]|$)"), "", v,
               ignore.case = TRUE))
  }
  vapply(x, function(v) {
    v <- sin_moneda(trimws(v))
    negativo <- grepl("^\\(.*\\)$", v)
    if (negativo) v <- sin_moneda(trimws(sub("\\)$", "", sub("^\\(", "", v))))
    v <- gsub("[[:space:]]", "", v)
    if (!nzchar(v)) return(NA_real_)
    exponente <- ""
    trozos <- regmatches(v, regexec("^(.+?)([eE][+-]?[0-9]+)$", v))[[1]]
    if (length(trozos) == 3 && grepl("[0-9]$", trozos[2])) {
      v <- trozos[2]; exponente <- trozos[3]
    }
    if (grepl(".", v, fixed = TRUE) && grepl(",", v, fixed = TRUE)) {
      # Con los dos signos manda como decimal el último: «1.234,56»
      # y «1,234.56» son el mismo número.
      ultimo_punto <- max(gregexpr(".", v, fixed = TRUE)[[1]])
      ultima_coma <- max(gregexpr(",", v, fixed = TRUE)[[1]])
      if (ultima_coma > ultimo_punto) {
        v <- sub(",", ".", gsub(".", "", v, fixed = TRUE), fixed = TRUE)
      } else {
        v <- gsub(",", "", v, fixed = TRUE)
      }
    } else if (grepl("^[+-]?[0-9]{1,3}([.][0-9]{3}){2,}$", v)) {
      v <- gsub(".", "", v, fixed = TRUE)  # miles: 1.250.000
    } else if (grepl("^[+-]?[0-9]{1,3}([,][0-9]{3}){2,}$", v)) {
      v <- gsub(",", "", v, fixed = TRUE)
    } else {
      v <- sub(",", ".", v, fixed = TRUE)
    }
    numero <- suppressWarnings(as.numeric(paste0(v, exponente)))
    if (negativo && !is.na(numero)) numero <- -abs(numero)
    numero
  }, numeric(1), USE.NAMES = FALSE)
}
"""

_PRELUDIO_R = Template(
    """# ETLMaster · banco de construcción
# $TITULO — $DESCRIPCION
# Paquete: $PAQUETE ($ORIGEN). Entra una tabla en «datos» y sale
# «resultado» como list(tabla = ..., cifra = ...), sin archivos, red
# ni sistema. Código visible y editable en la pieza.
$AVISOS
set.seed($SEMILLA)  # semilla visible: lo aleatorio se repite igual
$NUMERO.texto <- function(x) {
  x <- trimws(as.character(x)); x[is.na(x)] <- ""
  # Escrituras del sí/no: «Sí»/«SI»/«si»/«true» son un solo «sí» y
  # «No»/«NO»/«false» un solo «no», como en la validación de la pieza.
  bajo <- tolower(x)
  bajo <- gsub("á", "a", bajo, fixed = TRUE)
  bajo <- gsub("é", "e", bajo, fixed = TRUE)
  bajo <- gsub("í", "i", bajo, fixed = TRUE)
  bajo <- gsub("ó", "o", bajo, fixed = TRUE)
  bajo <- gsub("ú", "u", bajo, fixed = TRUE)
  x[bajo %in% c("si", "true")] <- "sí"
  x[bajo %in% c("no", "false")] <- "no"
  x
}
.col_num <- function(nombre) .numero(datos[[nombre]])
.col_txt <- function(nombre) .texto(datos[[nombre]])
.completas <- function(...) {
  partes <- list(...); ok <- rep(TRUE, length(partes[[1]]))
  for (parte in partes) {
    ok <- ok & !is.na(parte)
    if (is.character(parte)) ok <- ok & trimws(parte) != ""
  }
  ok
}
.coef <- function(modelo) {
  m <- summary(modelo)$coefficients
  data.frame(termino = rownames(m), estimacion = m[, 1],
             error_estandar = m[, 2], estadistico = m[, 3],
             valor_p = m[, 4], row.names = NULL, stringsAsFactors = FALSE)
}
.vector_marco <- function(nombre) {
  crudo <- datos[[nombre]]; num <- .numero(crudo); txt <- .texto(crudo)
  if (any(!is.na(num)) && all(txt == "" | !is.na(num))) return(num)
  txt[txt == ""] <- NA; factor(txt)
}
.marco <- function(nombre_y, nombres_x, y_numerica = TRUE) {
  marco <- data.frame(
    y = if (y_numerica) .col_num(nombre_y) else .vector_marco(nombre_y),
    stringsAsFactors = FALSE)
  for (i in seq_along(nombres_x)) marco[[paste0("x", i)]] <- .vector_marco(nombres_x[i])
  marco[complete.cases(marco), , drop = FALSE]
}
.filas_marco <- function(nombre_y, nombres_x, y_numerica = TRUE) {
  partes <- list(if (y_numerica) .col_num(nombre_y) else .vector_marco(nombre_y))
  for (nombre in nombres_x) partes[[length(partes) + 1]] <- .vector_marco(nombre)
  ok <- rep(TRUE, length(partes[[1]]))
  for (parte in partes) ok <- ok & !is.na(parte)
  ok
}
"""
)

_CIERRE_R = """
resultado$tabla <- as.data.frame(resultado$tabla, stringsAsFactors = FALSE)
rownames(resultado$tabla) <- NULL
resultado$cifra <- resultado$cifra[is.finite(resultado$cifra)]
"""


def _cuerpo(plantilla: str, **valores: str) -> str:
    return Template(plantilla).safe_substitute(**valores)


