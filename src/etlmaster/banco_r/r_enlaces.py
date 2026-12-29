"""Enlace oficial de R, paquetes fijados y plantillas de análisis."""

import re
import sys

from etlmaster.dominio.tipos import Tabla


def _tipo_numerico_r(tabla: Tabla, campo: str) -> str:
    """Tipo con el que leer un número para R: el declarado si es numérico."""
    columna = tabla.columna(campo)
    if columna is not None and columna.tipo in ("entero", "numero", "porcentaje", "duracion"):
        return columna.tipo
    return "numero"


def enlace_oficial_r(plataforma: str | None = None) -> str:
    """Enlace oficial de CRAN para el sistema del servidor.

    En Linux se enseñaba el instalador de
    Windows. R se instala donde corre ETLMaster, así que manda
    ``sys.platform`` del servidor, no el navegador.
    """
    sistema = plataforma if plataforma is not None else sys.platform
    if sistema.startswith("win"):
        return "https://cran.r-project.org/bin/windows/base/"
    if sistema == "darwin":
        return "https://cran.r-project.org/bin/macosx/"
    return "https://cran.r-project.org/bin/linux/"


ENLACE_OFICIAL_R = enlace_oficial_r()


def verificacion_descarga_r(plataforma: str | None = None) -> dict:
    """Cómo se instala R: a mano desde el enlace oficial, sin automática.

    ETLMaster no descarga ni ejecuta ningún instalador de R: enseña el
    enlace oficial de CRAN a la última versión y el botón «Comprobar
    R» para verificar después que quedó bien instalado.
    """
    return {
        "enlace_oficial": enlace_oficial_r(plataforma),
        "instalacion_automatica": False,
        "opciones_guiadas": [
            "Descargar la última versión de R desde el enlace oficial "
            "de CRAN e instalarla tú con doble clic y «Siguiente»; "
            "después pulsa «Comprobar R».",
            "En Linux o macOS, instalarlo con tu sistema y después pulsar «Comprobar R».",
            "Seguir sin R: el banco queda en gris y no deja hacer "
            "nada dentro; tus salidas se exportan y el dashboard "
            "funciona perfecto, sin cifras inventadas.",
        ],
    }


# Paquetes que el análisis necesita, con versión fijada. Hoy ninguno: la
# mediana por grupo y los atípicos salen de R base (median, quantile).
PAQUETES_R: dict[str, str] = {}
# SHA-256 fijado de cada paquete de PAQUETES_R (tarball de CRAN de la
# versión fijada). Sin huella fijada no se descarga ni se instala:
# install.packages(url) a secas ejecutaba código de red sin verificar.
# Hoy ningún paquete, así que ninguna huella; al añadir uno hay que
# fijar versión y huella a la vez o la instalación falla cerrada.
PAQUETES_R_SHA256: dict[str, str] = {}
TIEMPO_LIMITE_SEGUNDOS = 60
# Comprobar el estado debe responder pronto: si Rscript no contesta en
# este tiempo, Ajustes y ayuda lo dice en vez de quedarse esperando.
TIEMPO_LIMITE_ESTADO_SEGUNDOS = 15
TIEMPO_LIMITE_INSTALACION_SEGUNDOS = 900
MEMORIA_LIMITE_CODIGO_R_MB = 2048
MAX_FILAS_ANALISIS_R = 500_000
MAX_SALIDA_PROCESO_R_BYTES = 1_000_000
_PATRON_PAQUETE_R = re.compile(r"^[A-Za-z][A-Za-z0-9.]*[A-Za-z0-9]$|^[A-Za-z]$")
_PATRON_VERSION_R = re.compile(r"^[0-9]+(?:[.-][0-9]+)*$")

# Todas las plantillas leen el CSV de entrada con
# blank.lines.skip = FALSE: en una tabla de una sola columna una fila
# vacía viaja como línea «""» y read.csv la saltaba por defecto, así
# que R veía menos filas de las que llegan y las cuentas no cuadraban.
# Plantilla cerrada del análisis. Lee grupo/valor de un CSV temporal y
# escribe grupo/mediana/filas/atipicos en otro. Sin red, sin paquetes.
_PLANTILLA_ANALISIS = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]
salida <- args[2]
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
datos$valor <- suppressWarnings(as.numeric(datos$valor))
datos <- datos[!is.na(datos$valor), , drop = FALSE]
datos$grupo[is.na(datos$grupo)] <- "\u0001sin valor"
grupos <- sort(unique(datos$grupo))
resultado <- data.frame(grupo = character(), mediana = numeric(),
                        filas = integer(), atipicos = integer(),
                        stringsAsFactors = FALSE)
for (grupo in grupos) {
  valores <- datos$valor[datos$grupo == grupo]
  cuartiles <- quantile(valores, probs = c(0.25, 0.75), names = FALSE)
  rango <- cuartiles[2] - cuartiles[1]
  atipicos <- sum(valores < cuartiles[1] - 1.5 * rango |
                  valores > cuartiles[2] + 1.5 * rango)
  resultado <- rbind(resultado, data.frame(
    grupo = grupo, mediana = median(valores), filas = length(valores),
    atipicos = atipicos, stringsAsFactors = FALSE))
}
write.csv(resultado, salida, row.names = FALSE, fileEncoding = "UTF-8")
"""

# Código generado de «Comparar grupos» del banco. Lee
# grupo/valor de un CSV temporal y escribe clave=valor con el contraste
# de Welch, Mann-Whitney y Shapiro por grupo. R base, sin red ni paquetes.
# Plantilla cerrada del resumen estadístico del Dashboard. Mismo núcleo
# que el código R generado de «Resumir una columna» (descriptivos):
# media, mediana, desviación, cuartiles tipo 7 y atípicos a 1,5×IQR
# contados y nombrados, nunca quitados. Lee valor de un CSV temporal y
# escribe clave=valor. Sin red, sin paquetes.
_PLANTILLA_RESUMEN_COLUMNA = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]
salida <- args[2]
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
x <- suppressWarnings(as.numeric(datos$valor))
x <- x[!is.na(x)]
cuartiles <- quantile(x, probs = c(0.25, 0.75), names = FALSE)
iqr <- cuartiles[2] - cuartiles[1]
atipicos <- sort(x[x < cuartiles[1] - 1.5 * iqr |
                   x > cuartiles[2] + 1.5 * iqr])
desviacion <- if (length(x) > 1) sd(x) else NA
if (length(x) > 1 && !is.finite(desviacion)) {
  # Extremos opuestos cercanos al tope: sd desborda a Inf aunque la
  # desviación sí cabe. Se calcula escalada y se desescala, en R.
  escala <- max(abs(x))
  if (escala > 0) desviacion <- sd(x / escala) * escala
}
valores <- c(
  valores = length(x),
  media = mean(x),
  mediana = median(x),
  desviacion = desviacion,
  minimo = min(x),
  cuartil_1 = cuartiles[1],
  cuartil_3 = cuartiles[2],
  maximo = max(x),
  atipicos = length(atipicos)
)
lineas <- paste0(names(valores), "=",
                 format(valores, digits = 17, scientific = TRUE))
if (length(atipicos) > 0) {
  lineas <- c(lineas, paste0(
    "atipicos_lista=",
    paste(format(head(atipicos, 11), digits = 17, scientific = TRUE),
          collapse = ",")))
}
writeLines(lineas, salida, useBytes = TRUE)
"""

# Conceptos del elemento «Resumen estadístico» del Dashboard, en el
# orden en que se enseñan. La forma guardada no cambia: una fila por
# concepto con su valor, calculado con R.
CONCEPTOS_RESUMEN = (
    "Valores",
    "Media",
    "Mediana",
    "Desviación típica",
    "Mínimo",
    "Cuartil 1 (25 %)",
    "Cuartil 3 (75 %)",
    "Máximo",
    "Valores atípicos",
)

_PLANTILLA_COMPARAR_GRUPOS = """
args <- commandArgs(trailingOnly = TRUE)
entrada <- args[1]
salida <- args[2]
grupo_a <- args[3]
grupo_b <- args[4]
datos <- read.csv(entrada, colClasses = "character", check.names = FALSE,
                  na.strings = c(""), encoding = "UTF-8",
                  blank.lines.skip = FALSE)
datos$valor <- suppressWarnings(as.numeric(datos$valor))
datos <- datos[!is.na(datos$valor) & !is.na(datos$grupo), , drop = FALSE]
a <- datos$valor[datos$grupo == grupo_a]
b <- datos$valor[datos$grupo == grupo_b]
contraste <- t.test(b, a, var.equal = FALSE)
mann <- suppressWarnings(wilcox.test(b, a))
shapiro <- function(x) {
  if (length(x) < 3 || length(x) > 5000 || length(unique(x)) < 2) return(NA)
  tryCatch(shapiro.test(x)$p.value, error = function(error) NA)
}
valores <- c(
  intervalo_min = unname(contraste$conf.int[1]),
  intervalo_max = unname(contraste$conf.int[2]),
  p_valor = contraste$p.value,
  p_valor_mann_whitney = mann$p.value,
  shapiro_a = shapiro(a),
  shapiro_b = shapiro(b)
)
lineas <- paste0(names(valores), "=", format(valores, digits = 15, scientific = TRUE))
writeLines(lineas, salida, useBytes = TRUE)
"""

_PLANTILLA_ESTADO = """
cat(R.version.string, "\\n", sep = "")
paquetes <- strsplit(commandArgs(trailingOnly = TRUE)[1], ",", fixed = TRUE)[[1]]
paquetes <- paquetes[nzchar(paquetes)]
for (paquete in paquetes) {
  version <- tryCatch(
    as.character(utils::packageVersion(paquete)),
    error = function(error) "AUSENTE"
  )
  cat(paquete, "=", version, "\\n", sep = "")
}
"""

# --- Código R tocado del banco ---------------------------------
# Frontera declarada, sin prometer aislamiento absoluto:
# 1) Solo se ejecuta al pulsar ejecutar (nunca al abrir/guardar/insertar).
# 2) Validación estática previa: sin archivos, red, sistema, paquetes
#    nuevos ni trucos de evaluación (eval/get/parse/:: salvo stats:: y
#    graphics::, comillas invertidas, <<-). Lo prohibido se nombra en llano.
# 3) En R, el código se evalúa en un entorno propio cuyo padre es el
#    paquete stats (no el entorno global de la app), con las funciones
#    peligrosas tapadas por un error en llano, «datos» como única entrada
#    y «resultado» como única salida comprobada (tabla/cifra con topes).
# 4) Proceso Rscript sin shell, --vanilla, carpeta temporal como cwd,
#    entorno mínimo sin secretos, tiempo límite y salida con tope.
# 5) En Linux, si bubblewrap está y funciona, el proceso va además
#    sin red (namespaces, --unshare-all) y con el sistema de
#    archivos en solo lectura salvo su carpeta temporal; verificado
# en Linux. Si bubblewrap no puede,
#    se repite sin esa capa y el resto de la frontera queda intacto.
# 6) Límites de memoria y CPU por resource donde el sistema lo
#    permite (Linux/macOS); en Windows queda el límite de tiempo.
# Límites honestos: R no es una caja de arena; un código muy retorcido
