"""Plantillas R de las piezas y límites del código del banco."""


from etlmaster.servidor.entorno import en_contenedor  # noqa: F401

from .r_enlaces import _PATRON_PAQUETE_R, _PATRON_VERSION_R, MEMORIA_LIMITE_CODIGO_R_MB
from .r_validacion import _FUNCIONES_R_PROHIBIDAS

# Envoltorio en R del código tocado: lee «datos», evalúa el código en un
# entorno propio con lo peligroso tapado y escribe «resultado» ya
# comprobado. El error del código sale en un archivo aparte, con su
# línea, y se traduce a llano al leerlo (_error_r_en_llano).
_PLANTILLA_CODIGO_BANCO = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]; salida_tabla <- args[2]; salida_cifra <- args[3]
salida_error <- args[4]; ruta_codigo <- args[5]
semilla <- suppressWarnings(as.integer(args[6]))
salida_texto <- if (length(args) >= 7) args[7] else ""
salida_tipos <- if (length(args) >= 8) args[8] else ""
if (is.na(semilla)) semilla <- 20261213L
fallar <- function(mensaje) {
  writeLines(substr(mensaje, 1, 500), salida_error, useBytes = TRUE)
  quit(save = "no", status = 3)
}
datos <- tryCatch(
  read.csv(entrada, colClasses = "character", check.names = FALSE,
           na.strings = c(""), encoding = "UTF-8",
           blank.lines.skip = FALSE),
  error = function(error) fallar("No se ha podido preparar la tabla de entrada."))
for (columna in names(datos)) {
  valores <- datos[[columna]]
  numeros <- suppressWarnings(as.numeric(valores))
  if (all(is.na(valores) | !is.na(numeros))) datos[[columna]] <- numeros
}
codigo <- paste(readLines(ruta_codigo, warn = FALSE, encoding = "UTF-8"),
                collapse = "\\n")
expresiones <- tryCatch(parse(text = codigo, keep.source = TRUE),
  error = function(error) fallar(paste0(
    "Tu código R no se entiende: ", conditionMessage(error))))
referencias <- attr(expresiones, "srcref")
entorno <- new.env(parent = as.environment("package:stats"))
entorno$datos <- datos
tapadas <- c(__TAPADAS_R__)
for (nombre in tapadas) {
  entorno[[nombre]] <- local({
    n <- nombre
    function(...) stop(paste0("«", n, "» no se puede usar en el banco: ",
      "solo entra «datos» y sale «resultado», sin archivos, red ni sistema."))
  })
}
# cat sin archivo vale para depurar; con file= escribiría fuera.
entorno$cat <- function(..., file = "", sep = " ", fill = FALSE,
                        labels = NULL, append = FALSE) {
  if (!identical(file, "")) {
    stop("«cat» con «file =» no se puede usar en el banco: solo entra ",
         "«datos» y sale «resultado», sin archivos, red ni sistema.")
  }
  base::cat(..., file = "", sep = sep, fill = fill, labels = labels,
            append = append)
}
set.seed(semilla)
# Expresión a expresión para saber en qué línea falla: la de la
# expresión que se ejecutaba, afinada con la referencia más honda
# de la pila si el fallo nace dentro de una función propia.
for (indice in seq_along(expresiones)) {
  linea <- if (!is.null(referencias) &&
               length(referencias) >= indice &&
               !is.null(referencias[[indice]])) {
    as.integer(referencias[[indice]])[1]
  } else {
    1L
  }
  linea_honda <- NULL
  tryCatch(
    withCallingHandlers(
      eval(expresiones[[indice]], envir = entorno),
      error = function(error) {
        for (llamada in sys.calls()) {
          referencia <- attr(llamada, "srcref")
          if (!is.null(referencia)) {
            linea_honda <<- as.integer(referencia)[1]
          }
        }
      }),
    error = function(error) fallar(paste0(
      "línea ", if (!is.null(linea_honda)) linea_honda else linea,
      ": ", conditionMessage(error))))
}
if (!exists("resultado", envir = entorno, inherits = FALSE)) {
  fallar(paste0("Tu código R no deja ningún «resultado»: asigna ",
    "resultado <- tu tabla (o list(tabla = ..., cifra = ..., texto = ...))."))
}
resultado <- get("resultado", envir = entorno, inherits = FALSE)
tabla <- NULL; cifra <- NULL; texto <- NULL
if (is.data.frame(resultado)) {
  tabla <- resultado
} else if (is.list(resultado) && !is.null(resultado$tabla)) {
  tabla <- resultado$tabla; cifra <- resultado$cifra
  texto <- resultado$texto
} else if (is.numeric(resultado) && !is.null(names(resultado))) {
  cifra <- resultado
  tabla <- data.frame(nombre = names(resultado),
                      valor = as.numeric(resultado),
                      stringsAsFactors = FALSE)
} else {
  fallar(paste0("«resultado» debe ser una tabla (data.frame), un vector ",
    "numérico con nombres o list(tabla = ..., cifra = ..., texto = ...)."))
}
if (!is.data.frame(tabla)) fallar("La tabla de «resultado» no es una tabla.")
if (nrow(tabla) > 100000 || ncol(tabla) > 200) {
  fallar(paste0("«resultado» es demasiado grande para la pieza ",
    "(tope: 100.000 filas y 200 columnas). Agrupa o filtra antes."))
}
# La clase fecha viaja aparte: write.csv escribe una Date como
# «2023-01-01» y una POSIXct como «2023-01-01 09:30:00», igual que
# un texto, y al volver se perdía que eran fechas. Una línea por
# columna, en orden, dice «fecha», «fecha_hora» u «otro». La fecha
# con hora que llevaba zona escrita sale con su desplazamiento
# para no perder el instante; sin zona queda su hora de pared.
tipos_resultado <- character()
for (columna in names(tabla)) {
  valores <- tabla[[columna]]
  if (inherits(valores, "Date")) {
    tipos_resultado <- c(tipos_resultado, "fecha")
  } else if (inherits(valores, "POSIXt")) {
    tipos_resultado <- c(tipos_resultado, "fecha_hora")
    zona <- attr(valores, "tzone")
    if (!is.null(zona) && nzchar(zona)) {
      texto_momento <- as.character(valores)
      desplazamiento <- format(valores, "%z")
      con_valor <- !is.na(texto_momento)
      texto_momento[con_valor] <- paste0(texto_momento[con_valor],
                                         desplazamiento[con_valor])
      tabla[[columna]] <- texto_momento
    }
  } else {
    tipos_resultado <- c(tipos_resultado, "otro")
    if (is.factor(valores)) tabla[[columna]] <- as.character(valores)
    if (is.list(tabla[[columna]])) {
      fallar("«resultado» lleva una columna que no es de valores simples.")
    }
  }
}
write.csv(tabla, salida_tabla, row.names = FALSE, fileEncoding = "UTF-8")
if (nzchar(salida_tipos)) {
  writeLines(tipos_resultado, salida_tipos, useBytes = TRUE)
}
if (!is.null(cifra)) {
  if (!is.numeric(cifra) || is.null(names(cifra))) {
    fallar("La cifra de «resultado» debe ser un vector numérico con nombres.")
  }
  lineas <- paste0(names(cifra), "=",
                   format(as.numeric(cifra), digits = 15, scientific = TRUE))
  writeLines(lineas, salida_cifra, useBytes = TRUE)
}
if (!is.null(texto) && nzchar(salida_texto)) {
  if (!is.character(texto) || length(texto) != 1 || is.na(texto)) {
    fallar("El texto de «resultado» debe ser un solo texto.")
  }
  if (nchar(texto) > 20000) {
    fallar(paste0("El texto de «resultado» es demasiado largo para la ",
                  "pieza (tope: 20.000 caracteres)."))
  }
  writeLines(texto, salida_texto, useBytes = TRUE)
}
"""

# Las tapas del entorno salen de la misma lista que la validación
# estática: una sola fuente, sin divergencia entre lo que se prohíbe
# al escribir y lo que se tapa al ejecutar.
_PLANTILLA_CODIGO_BANCO = _PLANTILLA_CODIGO_BANCO.replace(
    "__TAPADAS_R__",
    ", ".join(f'"{nombre}"' for nombre in sorted(_FUNCIONES_R_PROHIBIDAS)),
)

# Plantilla cerrada de contingencia: lee las dos columnas y devuelve el
# valor p de chi-cuadrado o Fisher (simulado con semilla si se pide).
_PLANTILLA_CONTINGENCIA = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]; salida <- args[2]; metodo <- args[3]
simular <- identical(args[4], "1")
semilla <- suppressWarnings(as.integer(args[5]))
if (is.na(semilla)) semilla <- 20261213L
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
datos <- datos[!is.na(datos$en_filas) & !is.na(datos$en_columnas), , drop = FALSE]
cruce <- table(datos$en_filas, datos$en_columnas)
set.seed(semilla)
contraste <- if (identical(metodo, "fisher")) {
  fisher.test(cruce, simulate.p.value = simular, B = 10000)
} else {
  chisq.test(cruce, correct = FALSE, simulate.p.value = simular, B = 10000)
}
writeLines(paste0("p_valor=", format(contraste$p.value, digits = 15,
                                     scientific = TRUE)),
           salida, useBytes = TRUE)
"""

# Plantillas cerradas familia 2. Mismo patrón: CSV temporal
# con columnas renombradas, R base, clave=valor de vuelta. El
# coeficiente, el ajuste y la previsión puntual ya los calculó la
# pieza; aquí solo viaja el contraste (intervalo, p, errores estándar
# e intervalo de predicción).
_PLANTILLA_CORRELACION = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]; salida <- args[2]; metodo <- args[3]
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
datos$x <- suppressWarnings(as.numeric(datos$x))
datos$y <- suppressWarnings(as.numeric(datos$y))
datos <- datos[!is.na(datos$x) & !is.na(datos$y), , drop = FALSE]
valores <- c()
if (metodo %in% c("ambos", "pearson")) {
  pearson <- cor.test(datos$x, datos$y, method = "pearson")
  valores <- c(valores,
    pearson_intervalo_min = unname(pearson$conf.int[1]),
    pearson_intervalo_max = unname(pearson$conf.int[2]),
    pearson_p = pearson$p.value)
}
if (metodo %in% c("ambos", "spearman")) {
  spearman <- suppressWarnings(cor.test(datos$x, datos$y, method = "spearman"))
  valores <- c(valores, spearman_p = spearman$p.value)
}
lineas <- paste0(names(valores), "=", format(valores, digits = 15, scientific = TRUE))
writeLines(lineas, salida, useBytes = TRUE)
"""

_PLANTILLA_REGRESION = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]; salida <- args[2]
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
for (columna in names(datos)) {
  datos[[columna]] <- suppressWarnings(as.numeric(datos[[columna]]))
}
datos <- datos[complete.cases(datos), , drop = FALSE]
predictoras <- setdiff(names(datos), "y")
modelo <- lm(reformulate(predictoras, response = "y"), data = datos)
resumen <- summary(modelo)
coeficientes <- resumen$coefficients
valores <- c()
for (i in seq_len(nrow(coeficientes))) {
  valores[paste0("coef_", i - 1, "_error")] <- coeficientes[i, "Std. Error"]
  valores[paste0("coef_", i - 1, "_t")] <- coeficientes[i, "t value"]
  valores[paste0("coef_", i - 1, "_p")] <- coeficientes[i, "Pr(>|t|)"]
}
valores["r2"] <- resumen$r.squared
valores["r2_ajustado"] <- resumen$adj.r.squared
valores["sigma"] <- resumen$sigma
f <- resumen$fstatistic
if (!is.null(f)) {
  valores["p_modelo"] <- pf(f[1], f[2], f[3], lower.tail = FALSE)
}
lineas <- paste0(names(valores), "=", format(valores, digits = 15, scientific = TRUE))
writeLines(lineas, salida, useBytes = TRUE)
"""

_PLANTILLA_SERIE_TEMPORAL = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]; salida <- args[2]
periodo <- suppressWarnings(as.integer(args[3]))
pasos <- suppressWarnings(as.integer(args[4]))
if (is.na(periodo)) periodo <- 0L
if (is.na(pasos) || pasos < 1L) pasos <- 1L
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
valores <- suppressWarnings(as.numeric(datos$valor))
valores <- valores[!is.na(valores)]
n <- length(valores); t <- seq_len(n)
if (periodo >= 2 && n >= 2 * periodo) {
  posicion <- factor((t - 1) %% periodo + 1)
  modelo <- lm(valores ~ t + posicion)
  futuro <- data.frame(t = (n + 1):(n + pasos),
    posicion = factor(((n + 1):(n + pasos) - 1) %% periodo + 1,
                      levels = levels(posicion)))
} else {
  modelo <- lm(valores ~ t)
  futuro <- data.frame(t = (n + 1):(n + pasos))
}
prevision <- predict(modelo, newdata = futuro,
                     interval = "prediction", level = 0.95)
salida_valores <- c()
for (i in seq_len(pasos)) {
  salida_valores[paste0("prev_", i)] <- prevision[i, "fit"]
  salida_valores[paste0("prev_", i, "_min")] <- prevision[i, "lwr"]
  salida_valores[paste0("prev_", i, "_max")] <- prevision[i, "upr"]
}
lineas <- paste0(names(salida_valores), "=",
                 format(salida_valores, digits = 15, scientific = TRUE))
writeLines(lineas, salida, useBytes = TRUE)
"""


# Mensaje único para el camino Docker: en llano, con el camino correcto.
MENSAJE_R_EN_DOCKER = (
    "En espera: falta R en esta copia de Docker. R es una dependencia "
    "externa guiada, no viene incluido en ETLMaster, y desde el "
    "contenedor no se puede instalar en tu Windows; además, un R "
    "instalado en tu Windows no lo vería el contenedor. El dashboard "
    "funciona perfecto sin R y tus salidas se exportan; el banco de "
    "trabajo de R queda en gris y no deja hacer nada dentro. "
    "Si quieres que "
    "calculen con R, abre ETLMaster en tu Windows desde su acceso "
    "directo, "
    "descarga ahí la última versión de R desde el enlace oficial "
    "de CRAN, instálala y pulsa «Comprobar R»."
)

# Significado llano de los códigos de salida del instalador de R
# (Inno Setup), para no tirar el código a la basura al fallar.
_SIGNIFICADO_CODIGO_INSTALADOR = {
    1: "el instalador no ha podido ni arrancar",
    2: "la instalación se ha cancelado antes de empezar",
    3: "ha habido un error grave preparando la instalación",
    4: "ha habido un error grave durante la instalación",
    5: "la instalación se ha cancelado mientras instalaba",
}


def url_paquete_cran(paquete: str, version: str) -> str:
    """Dirección del paquete fijado en el archivo de CRAN.

    Args:
        paquete: nombre del paquete de R.
        version: versión fijada que la app instala.

    Returns:
        URL del ``.tar.gz`` de esa versión exacta en CRAN.
    """
    if not _PATRON_PAQUETE_R.fullmatch(paquete) or not _PATRON_VERSION_R.fullmatch(version):
        raise ValueError("Paquete o versión de R no válidos.")
    return f"https://cran.r-project.org/src/contrib/Archive/{paquete}/{paquete}_{version}.tar.gz"


def _limites_codigo_banco(tiempo_limite: int):
    """Límites memoria/CPU/archivo para el hijo de código del banco.

    Devuelve la función ``preexec_fn`` o ``None`` si el sistema no
    tiene ``resource`` (Windows: queda el límite de tiempo, declarado
    en la interfaz). Memoria generosa para R base; lo que se busca es
    que un código que se desboca muera en su pieza, no en la app.
    """
    try:
        import resource
    except ImportError:
        return None

    def aplicar() -> None:
        memoria = MEMORIA_LIMITE_CODIGO_R_MB * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memoria, memoria))
        resource.setrlimit(resource.RLIMIT_CPU, (tiempo_limite + 5, tiempo_limite + 10))
        resource.setrlimit(resource.RLIMIT_FSIZE, (256 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return aplicar

