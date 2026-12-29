"""Generadores de código R de cada pieza estadística."""

from typing import Any

from .piezas_catalogo import SEMILLA_DEFECTO_ESTADISTICA
from .piezas_codigo_r import (
    _CIERRE_R,
    _PRELUDIO_R,
    CODIGO_R_NUMERO,
    _columna_r,
    _columnas_r,
    _cuerpo,
    _exito_r,
    _numero_r,
    _r_texto,
    _resolver_parametros,
    _texto_r,
    _validar_semilla,
    entrada_estadistica,
)

# -- Generadores de código R por hueco (datos -> resultado) ----------------

_GENERADORES: dict[str, Any] = {
    "anova": lambda p, semilla: _cuerpo(
        """
valores <- .col_num($VALOR); grupos <- .col_txt($GRUPO)
ok <- .completas(valores, grupos); valores <- valores[ok]; grupos <- factor(grupos[ok])
modelo <- aov(valores ~ grupos)
resumen <- summary(modelo)[[1]]
pares <- TukeyHSD(modelo)[[1]]  # qué pares difieren, ya corregido
kruskal <- kruskal.test(valores, grupos)  # alternativa sin suponer campana
resultado <- list(
  tabla = data.frame(par = rownames(pares), diferencia = pares[, "diff"],
                     intervalo_min = pares[, "lwr"], intervalo_max = pares[, "upr"],
                     valor_p = pares[, "p adj"], row.names = NULL,
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(valores), grupos = nlevels(grupos),
            p_anova = resumen[["Pr(>F)"]][1], p_kruskal_wallis = kruskal$p.value,
            eta_cuadrado = resumen[["Sum Sq"]][1] / sum(resumen[["Sum Sq"]])))
""",
        VALOR=_columna_r(p, "columna_valor"),
        GRUPO=_columna_r(p, "columna_grupo"),
    ),
    "pareadas": lambda p, semilla: _cuerpo(
        """
antes <- .col_num($ANTES); despues <- .col_num($DESPUES)
ok <- .completas(antes, despues); antes <- antes[ok]; despues <- despues[ok]
diferencia <- despues - antes
wilcoxon <- suppressWarnings(wilcox.test(despues, antes, paired = TRUE))
if (sd(diferencia) == 0) {
  # Cambio fijo en todas las parejas: t.test se niega («data are
  # essentially constant») pero el cambio es exacto, sin dispersión.
  intervalo <- c(mean(diferencia), mean(diferencia))
  p_valor <- if (mean(diferencia) == 0) 1 else wilcoxon$p.value
  p_wilcoxon <- if (mean(diferencia) == 0) 1 else wilcoxon$p.value
  dz <- NA_real_  # sin dispersión no hay tamaño de efecto finito
} else {
  contraste <- t.test(despues, antes, paired = TRUE)
  intervalo <- contraste$conf.int
  p_valor <- contraste$p.value
  p_wilcoxon <- wilcoxon$p.value
  dz <- mean(diferencia) / sd(diferencia)
}
resultado <- list(
  tabla = data.frame(momento = c("antes", "después", "cambio"),
                     media = c(mean(antes), mean(despues), mean(diferencia)),
                     mediana = c(median(antes), median(despues), median(diferencia)),
                     desviacion = c(sd(antes), sd(despues), sd(diferencia)),
                     filas = length(antes), stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(antes), diferencia_media = mean(diferencia),
            intervalo_min = intervalo[1],
            intervalo_max = intervalo[2], p_valor = p_valor,
            p_wilcoxon = p_wilcoxon,
            tamano_efecto_dz = dz))
""",
        ANTES=_columna_r(p, "columna_antes"),
        DESPUES=_columna_r(p, "columna_despues"),
    ),
    "una_muestra": lambda p, semilla: _cuerpo(
        """
valores <- .col_num($VALOR); valores <- valores[!is.na(valores)]
referencia <- $REFERENCIA  # la escribes tú, en tus unidades
contraste <- t.test(valores, mu = referencia)
wilcoxon <- suppressWarnings(wilcox.test(valores, mu = referencia))
resultado <- list(
  tabla = data.frame(filas = length(valores), media = mean(valores),
                     mediana = median(valores), desviacion = sd(valores),
                     referencia = referencia),
  cifra = c(filas_usadas = length(valores), media = mean(valores),
            diferencia = mean(valores) - referencia,
            intervalo_min = contraste$conf.int[1],
            intervalo_max = contraste$conf.int[2], p_valor = contraste$p.value,
            p_wilcoxon = wilcoxon$p.value))
""",
        VALOR=_columna_r(p, "columna_valor"),
        REFERENCIA=_numero_r(p, "referencia"),
    ),
    "tost": lambda p, semilla: _cuerpo(
        """
valores <- .col_num($VALOR); grupos <- .col_txt($GRUPO)
ok <- .completas(valores, grupos); valores <- valores[ok]; grupos <- grupos[ok]
niveles <- sort(unique(grupos)); a <- valores[grupos == niveles[1]]
b <- valores[grupos == niveles[2]]
margen <- $MARGEN  # diferencia que te da igual; sin margen no hay resultado
alfa <- $ALFA
contraste <- t.test(b, a, var.equal = FALSE)  # Welch
diferencia <- mean(b) - mean(a); error <- contraste$stderr
grados <- unname(contraste$parameter)
p_inferior <- pt((diferencia + margen) / error, grados, lower.tail = FALSE)
p_superior <- pt((diferencia - margen) / error, grados)
p_tost <- max(p_inferior, p_superior)
semi <- qt(1 - alfa, grados) * error  # intervalo 1-2*alfa, el de TOST
resultado <- list(
  tabla = data.frame(grupo = niveles, media = c(mean(a), mean(b)),
                     filas = c(length(a), length(b)), stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(valores), diferencia = diferencia, margen = margen,
            intervalo_min = diferencia - semi, intervalo_max = diferencia + semi,
            p_tost = p_tost, equivalente_1_si = as.numeric(p_tost < alfa)))
""",
        VALOR=_columna_r(p, "columna_valor"),
        GRUPO=_columna_r(p, "columna_grupo"),
        MARGEN=_numero_r(p, "margen"),
        ALFA=_numero_r(p, "alfa"),
    ),
    "ancova": lambda p, semilla: _cuerpo(
        """
y <- .col_num($VALOR); grupo <- .col_txt($GRUPO); covariable <- .col_num($COVARIABLE)
ok <- .completas(y, grupo, covariable)
marco <- data.frame(y = y[ok], grupo = factor(grupo[ok]), covariable = covariable[ok])
modelo <- lm(y ~ grupo + covariable, data = marco)  # con ajuste
sin_ajuste <- lm(y ~ grupo, data = marco)  # sin ajuste, para comparar
tabla_anova <- anova(modelo)
tabla <- .coef(modelo)
# La tabla nombra la columna real de cada término, no «grupoB».
tabla$termino <- ifelse(tabla$termino == "(Intercept)", "constante",
  ifelse(tabla$termino == "covariable", $COVARIABLE,
    paste0($GRUPO, ": ", sub("^grupo", "", tabla$termino))))
resultado <- list(
  tabla = tabla,
  cifra = c(filas_usadas = nrow(marco),
            p_grupo_ajustado = tabla_anova[["Pr(>F)"]][1],
            p_covariable = tabla_anova[["Pr(>F)"]][2],
            r2_con_ajuste = summary(modelo)$r.squared,
            r2_sin_ajuste = summary(sin_ajuste)$r.squared))
""",
        VALOR=_columna_r(p, "columna_valor"),
        GRUPO=_columna_r(p, "columna_grupo"),
        COVARIABLE=_columna_r(p, "columna_covariable"),
    ),
    "manova": lambda p, semilla: _cuerpo(
        """
nombres <- $RESPUESTAS; grupo <- .col_txt($GRUPO)
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
ok <- complete.cases(matriz) & grupo != ""
matriz <- matriz[ok, , drop = FALSE]; grupo <- factor(grupo[ok])
modelo <- manova(matriz ~ grupo)
global <- summary(modelo, test = "Pillai")$stats
por_medida <- sapply(seq_len(ncol(matriz)), function(i)
  anova(lm(matriz[, i] ~ grupo))[["Pr(>F)"]][1])
resultado <- list(
  tabla = data.frame(medida = nombres, valor_p = por_medida,
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(matriz), grupos = nlevels(grupo),
            pillai = global[1, "Pillai"], p_global = global[1, "Pr(>F)"]))
""",
        RESPUESTAS=_columnas_r(p, "columnas_respuesta", 2),
        GRUPO=_columna_r(p, "columna_grupo"),
    ),
    "logistica": lambda p, semilla: _cuerpo(
        """
nombres_x <- $PREDICTORAS
marco <- .marco($RESPUESTA, nombres_x, y_numerica = FALSE)
marco$y <- as.integer(as.character(marco$y) == $EXITO)
modelo <- glm(y ~ ., data = marco, family = binomial())
tabla <- .coef(modelo)
# La tabla nombra la columna real de cada término, no «x1».
tabla$termino <- ifelse(tabla$termino == "(Intercept)", "constante",
  nombres_x[as.integer(sub("^x", "", tabla$termino))])
tabla$razon_probabilidades <- exp(tabla$estimacion)  # odds ratio
tabla$intervalo_min <- exp(tabla$estimacion - qnorm(0.975) * tabla$error_estandar)
tabla$intervalo_max <- exp(tabla$estimacion + qnorm(0.975) * tabla$error_estandar)
# Con separación perfecta la razón no es finita: queda vacío, no Inf.
for (columna_or in c("razon_probabilidades", "intervalo_min", "intervalo_max"))
  tabla[[columna_or]][!is.finite(tabla[[columna_or]])] <- NA
ajustados <- fitted(modelo); n1 <- sum(marco$y == 1); n0 <- sum(marco$y == 0)
auc <- (sum(rank(ajustados)[marco$y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0)
resultado <- list(
  tabla = tabla,
  cifra = c(filas_usadas = nrow(marco), proporcion_si = mean(marco$y),
            auc = auc,
            separacion_perfecta_1_si = as.numeric(
              any(ajustados < 1e-10 | ajustados > 1 - 1e-10))))
""",
        RESPUESTA=_columna_r(p, "columna_respuesta"),
        PREDICTORAS=_columnas_r(p, "columnas_predictoras"),
        EXITO=_exito_r(p, "valor_exito"),
    ),
    "poisson": lambda p, semilla: _cuerpo(
        """
nombres_x <- $PREDICTORAS; exposicion <- $EXPOSICION; metodo <- $METODO
nombres_todos <- if (nzchar(exposicion)) c(nombres_x, exposicion) else nombres_x
marco <- .marco($RESPUESTA, nombres_todos)
terminos <- paste0("x", seq_along(nombres_x))
if (nzchar(exposicion)) {
  terminos <- c(terminos, paste0("offset(log(x", length(nombres_todos), "))"))
}
formula_modelo <- as.formula(paste("y ~", paste(terminos, collapse = " + ")))
modelo <- glm(formula_modelo, data = marco, family = poisson())
dispersion <- sum(residuals(modelo, type = "pearson")^2) / df.residual(modelo)
uso_negativa <- metodo == "binomial_negativa" ||
  (metodo == "auto" && is.finite(dispersion) && dispersion > 1.5)
if (uso_negativa) {  # sobredispersión: binomial negativa, declarado
  modelo <- MASS::glm.nb(formula_modelo, data = marco)
}
tabla <- .coef(modelo)
# La tabla nombra la columna real de cada término, no «x1».
tabla$termino <- ifelse(tabla$termino == "(Intercept)", "constante",
  nombres_x[as.integer(sub("^x", "", tabla$termino))])
tabla$razon_tasas <- exp(tabla$estimacion)
resultado <- list(
  tabla = tabla,
  cifra = c(filas_usadas = nrow(marco), dispersion_poisson = dispersion,
            binomial_negativa_1_si = as.numeric(uso_negativa),
            aic = AIC(modelo)))
""",
        RESPUESTA=_columna_r(p, "columna_respuesta"),
        PREDICTORAS=_columnas_r(p, "columnas_predictoras"),
        EXPOSICION=_r_texto(p.get("columna_exposicion") or ""),
        METODO=_texto_r(p, "metodo"),
    ),
    "moderacion": lambda p, semilla: _cuerpo(
        """
y <- .col_num($Y); x <- .col_num($X)
moderadora_cruda <- datos[[$MODERADORA]]
moderadora_num <- .numero(moderadora_cruda); moderadora_txt <- .texto(moderadora_cruda)
moderadora <- if (any(!is.na(moderadora_num)) &&
                   all(moderadora_txt == "" | !is.na(moderadora_num))) {
  moderadora_num
} else {
  factor(ifelse(moderadora_txt == "", NA, moderadora_txt))
}
ok <- .completas(y, x, moderadora)
marco <- data.frame(y = y[ok], x = x[ok], moderadora = moderadora[ok])
modelo <- lm(y ~ x * moderadora, data = marco)  # interacción: depende de…
tabla <- .coef(modelo)
# La tabla nombra las columnas reales, no «x» ni «moderadora».
tabla$termino <- ifelse(tabla$termino == "(Intercept)", "constante",
  ifelse(tabla$termino == "x", $X,
    ifelse(tabla$termino == "moderadora", $MODERADORA,
      ifelse(tabla$termino == "x:moderadora",
        paste($X, "×", $MODERADORA),
        sub("^moderadora", paste0($MODERADORA, ": "), tabla$termino)))))
fila_interaccion <- grep(":", tabla$termino)[1]
# El gráfico que manda: la relación por niveles de la moderadora.
# graphics::plot(marco$x, marco$y, col = marco$moderadora)
resultado <- list(
  tabla = tabla,
  cifra = c(filas_usadas = nrow(marco), r2 = summary(modelo)$r.squared,
            p_interaccion = tabla$valor_p[fila_interaccion]))
""",
        Y=_columna_r(p, "columna_y"),
        X=_columna_r(p, "columna_x"),
        MODERADORA=_columna_r(p, "columna_moderadora"),
    ),
    "random_forest": lambda p, semilla: _cuerpo(
        """
# Bosque aleatorio con rpart (paquete recomendado que viaja con R):
# cada árbol se entrena con una muestra con reemplazo y un subconjunto
# aleatorio de columnas; el voto/promedio de los árboles predice y el
# error fuera de bolsa (OOB) sale de las filas que cada árbol no vio.
nombres_x <- $PREDICTORAS; tarea <- $TAREA
marco <- .marco($RESPUESTA, nombres_x, y_numerica = tarea == "regresion")
if (tarea == "clasificacion") marco$y <- factor(as.character(marco$y))
indices <- sample(seq_len(nrow(marco)),
                  size = max(1, floor(nrow(marco) * (1 - $PROPORCION))))
entrena <- marco[indices, , drop = FALSE]; prueba <- marco[-indices, , drop = FALSE]
n_arboles <- $ARBOLES; n_x <- length(nombres_x)
mtry <- max(1, floor(if (tarea == "clasificacion") sqrt(n_x) else n_x / 3))
columnas_x <- paste0("x", seq_len(n_x))
importancia <- setNames(rep(0, n_x), columnas_x)
pred_prueba <- list(); pred_oob <- list(); filas_oob <- list()
for (arbol in seq_len(n_arboles)) {
  muestra <- sample(seq_len(nrow(entrena)), replace = TRUE)
  elegidas <- sort(sample(columnas_x, size = min(mtry, n_x)))
  formula_arbol <- as.formula(paste("y ~", paste(elegidas, collapse = " + ")))
  modelo <- rpart::rpart(formula_arbol, data = entrena[muestra, , drop = FALSE],
    method = if (tarea == "clasificacion") "class" else "anova",
    control = rpart::rpart.control(minsplit = 2, cp = 0, maxdepth = 30))
  if (!is.null(modelo$variable.importance)) {
    nombres_imp <- names(modelo$variable.importance)
    importancia[nombres_imp] <- importancia[nombres_imp] +
      as.numeric(modelo$variable.importance)
  }
  pred_prueba[[arbol]] <- if (tarea == "clasificacion") {
    as.character(predict(modelo, newdata = prueba, type = "class"))
  } else as.numeric(predict(modelo, newdata = prueba))
  fuera <- setdiff(seq_len(nrow(entrena)), unique(muestra))
  if (length(fuera)) {
    filas_oob[[arbol]] <- fuera
    pred_oob[[arbol]] <- if (tarea == "clasificacion") {
      as.character(predict(modelo, newdata = entrena[fuera, , drop = FALSE],
                           type = "class"))
    } else as.numeric(predict(modelo, newdata = entrena[fuera, , drop = FALSE]))
  }
}
votar <- function(predicciones, n) {
  matriz <- matrix(unlist(predicciones), nrow = n)
  if (tarea == "regresion") return(rowMeans(matriz))
  apply(matriz, 1, function(fila) names(sort(table(fila), decreasing = TRUE))[1])
}
predicho <- votar(pred_prueba, nrow(prueba))
# Error OOB: voto solo de los árboles que no vieron cada fila.
oob <- rep(NA, nrow(entrena))
for (fila in seq_len(nrow(entrena))) {
  votos <- c()
  for (arbol in seq_along(pred_oob))
    if (fila %in% filas_oob[[arbol]])
      votos <- c(votos, pred_oob[[arbol]][match(fila, filas_oob[[arbol]])])
  if (length(votos)) oob[fila] <- if (tarea == "regresion") {
    mean(as.numeric(votos))
  } else names(sort(table(votos), decreasing = TRUE))[1]
}
con_oob <- !is.na(oob)
error_oob <- if (tarea == "clasificacion") {
  mean(as.character(oob[con_oob]) != as.character(entrena$y[con_oob]))
} else mean((as.numeric(oob[con_oob]) - entrena$y[con_oob])^2)
resultado <- list(
  tabla = data.frame(
    columna = nombres_x,
    importancia = as.numeric(importancia[columnas_x]),
    stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(marco), filas_prueba = nrow(prueba),
            acierto_fuera_muestra = if (tarea == "clasificacion")
              mean(as.character(predicho) == as.character(prueba$y)) else NA,
            rmse_fuera_muestra = if (tarea == "regresion")
              sqrt(mean((predicho - prueba$y)^2)) else NA,
            error_oob = error_oob))
""",
        RESPUESTA=_columna_r(p, "columna_respuesta"),
        PREDICTORAS=_columnas_r(p, "columnas_predictoras"),
        TAREA=_texto_r(p, "tarea"),
        PROPORCION=_numero_r(p, "proporcion_prueba"),
        ARBOLES=_numero_r(p, "numero_arboles"),
        SEMILLA_CODIGO=str(semilla),
    ),
    "icc": lambda p, semilla: _cuerpo(
        """
nombres <- $MEDICIONES
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
matriz <- matriz[complete.cases(matriz), , drop = FALSE]
n <- nrow(matriz); k <- ncol(matriz); media <- mean(matriz)
ss_casos <- k * sum((rowMeans(matriz) - media)^2)
ss_jueces <- n * sum((colMeans(matriz) - media)^2)
ss_total <- sum((matriz - media)^2); ss_error <- ss_total - ss_casos - ss_jueces
cm_casos <- ss_casos / (n - 1); cm_jueces <- ss_jueces / (k - 1)
cm_error <- ss_error / ((n - 1) * (k - 1))
icc_consistencia <- (cm_casos - cm_error) / (cm_casos + (k - 1) * cm_error)
icc_acuerdo <- (cm_casos - cm_error) /
  (cm_casos + (k - 1) * cm_error + k / n * (cm_jueces - cm_error))
icc <- if ($TIPO == "jueces_distintos") icc_acuerdo else icc_consistencia
resultado <- list(
  tabla = data.frame(fuente = c("casos", "jueces", "error"),
                     grados_libertad = c(n - 1, k - 1, (n - 1) * (k - 1)),
                     cuadrado_medio = c(cm_casos, cm_jueces, cm_error),
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = n, mediciones = k, icc = icc,
            icc_consistencia = icc_consistencia, icc_acuerdo = icc_acuerdo))
""",
        MEDICIONES=_columnas_r(p, "columnas_mediciones", 2),
        TIPO=_texto_r(p, "tipo_icc"),
    ),
    "bland_altman": lambda p, semilla: _cuerpo(
        """
a <- .col_num($A); b <- .col_num($B)
ok <- .completas(a, b); a <- a[ok]; b <- b[ok]
diferencia <- b - a; media <- (a + b) / 2
sesgo <- mean(diferencia); dispersion <- sd(diferencia)
limite_inferior <- sesgo - 1.96 * dispersion
limite_superior <- sesgo + 1.96 * dispersion
resultado <- list(
  tabla = data.frame(media_de_ambos = media, diferencia = diferencia),
  cifra = c(filas_usadas = length(a), sesgo_medio = sesgo,
            limite_inferior = limite_inferior, limite_superior = limite_superior,
            proporcion_dentro = mean(diferencia >= limite_inferior &
                                     diferencia <= limite_superior)))
""",
        A=_columna_r(p, "columna_metodo_a"),
        B=_columna_r(p, "columna_metodo_b"),
    ),
    "binomial": lambda p, semilla: _cuerpo(
        """
valores <- .col_txt($COLUMNA); valores <- valores[valores != ""]
n <- length(valores); exitos <- sum(valores == $EXITO)
proporcion_esperada <- $ESPERADA  # la escribes tú antes de ver el resultado
nivel <- $NIVEL
contraste <- binom.test(exitos, n, p = proporcion_esperada, conf.level = nivel)
resultado <- list(
  tabla = data.frame(filas = n, exitos = exitos, proporcion = exitos / n,
                     esperada = proporcion_esperada),
  cifra = c(filas_usadas = n, proporcion = exitos / n,
            intervalo_min = contraste$conf.int[1],
            intervalo_max = contraste$conf.int[2], p_valor = contraste$p.value))
""",
        COLUMNA=_columna_r(p, "columna"),
        EXITO=_exito_r(p, "valor_exito"),
        ESPERADA=_numero_r(p, "proporcion_esperada"),
        NIVEL=_numero_r(p, "nivel_confianza"),
    ),
    "ab": lambda p, semilla: _cuerpo(
        """
grupo <- .col_txt($GRUPO); resultado_col <- .col_txt($RESULTADO)
ok <- .completas(grupo, resultado_col)
grupo <- grupo[ok]; resultado_col <- resultado_col[ok]
niveles <- sort(unique(grupo))
exitos <- sapply(niveles, function(nivel) sum(grupo == nivel & resultado_col == $EXITO))
totales <- sapply(niveles, function(nivel) sum(grupo == nivel))
proporciones <- exitos / totales
fisher <- fisher.test(matrix(c(exitos, totales - exitos), nrow = 2))
if (sum(exitos) == 0 || sum(exitos) == sum(totales)) {
  # Nadie convierte o convierten todos en ambas versiones:
  # prop.test devuelve NaN; la diferencia es 0 y el intervalo sale
  # de Wilson por grupo (Newcombe), sin inventar un valor p.
  wilson <- function(x, n) {
    z <- qnorm(1 - (1 - $NIVEL) / 2); p <- x / n
    den <- 1 + z^2 / n
    centro <- (p + z^2 / (2 * n)) / den
    semi <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / den
    c(max(0, centro - semi), min(1, centro + semi))
  }
  ia <- wilson(exitos[1], totales[1]); ib <- wilson(exitos[2], totales[2])
  intervalo <- c(ib[1] - ia[2], ib[2] - ia[1]); p_valor <- 1
} else {
  contraste <- prop.test(exitos, totales, correct = FALSE, conf.level = $NIVEL)
  intervalo <- c(-contraste$conf.int[2], -contraste$conf.int[1])
  p_valor <- contraste$p.value
}
resultado <- list(
  tabla = data.frame(version = niveles, filas = totales, conversiones = exitos,
                     proporcion = proporciones, stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(grupo),
            diferencia = unname(proporciones[2] - proporciones[1]),
            intervalo_min = intervalo[1],
            intervalo_max = intervalo[2],
            p_valor = p_valor, p_fisher = fisher$p.value))
""",
        GRUPO=_columna_r(p, "columna_grupo"),
        RESULTADO=_columna_r(p, "columna_resultado"),
        EXITO=_exito_r(p, "valor_exito"),
        NIVEL=_numero_r(p, "nivel_confianza"),
    ),
    "mcnemar": lambda p, semilla: _cuerpo(
        """
antes <- .col_txt($ANTES); despues <- .col_txt($DESPUES)
ok <- .completas(antes, despues); antes <- antes[ok]; despues <- despues[ok]
antes_si <- antes == $EXITO; despues_si <- despues == $EXITO
cruce <- table(factor(antes_si, levels = c(FALSE, TRUE)),
               factor(despues_si, levels = c(FALSE, TRUE)))
discordantes <- cruce[1, 2] + cruce[2, 1]
# t(cruce): as.integer lee por columnas y la tabla se etiqueta por
# filas (antes, despues); sin transponer, los discordantes salían
# cruzados (no->sí contado como sí->no).
p_valor <- if (discordantes > 0) mcnemar.test(cruce, correct = FALSE)$p.value else 1
resultado <- list(
  tabla = data.frame(antes = c("no", "no", "sí", "sí"),
                     despues = c("no", "sí", "no", "sí"),
                     filas = as.integer(t(cruce)), stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(antes), proporcion_antes = mean(antes_si),
            proporcion_despues = mean(despues_si),
            cambio = mean(despues_si) - mean(antes_si),
            cambian = discordantes, p_valor = p_valor))
""",
        ANTES=_columna_r(p, "columna_antes"),
        DESPUES=_columna_r(p, "columna_despues"),
        EXITO=_exito_r(p, "valor_exito"),
    ),
    "intervalo_proporcion": lambda p, semilla: _cuerpo(
        """
valores <- .col_txt($COLUMNA); valores <- valores[valores != ""]
n <- length(valores); exitos <- sum(valores == $EXITO); nivel <- $NIVEL
contraste <- binom.test(exitos, n, conf.level = nivel)
resultado <- list(
  tabla = data.frame(filas = n, exitos = exitos, proporcion = exitos / n,
                     intervalo_min = contraste$conf.int[1],
                     intervalo_max = contraste$conf.int[2]),
  cifra = c(filas_usadas = n, proporcion = exitos / n,
            intervalo_min = contraste$conf.int[1],
            intervalo_max = contraste$conf.int[2]))
""",
        COLUMNA=_columna_r(p, "columna"),
        EXITO=_exito_r(p, "valor_exito"),
        NIVEL=_numero_r(p, "nivel_confianza"),
    ),
    "arima": lambda p, semilla: _cuerpo(
        """
valores <- .col_num($VALOR); tiempo <- $TIEMPO
if (nzchar(tiempo)) {
  textos_tiempo <- .col_txt(tiempo)
  # Tiempo numérico (año 2015..2026, mes 1..24, índice): es el caso
  # más común y no es una fecha; se ordena por el número tal cual.
  numeros_tiempo <- .numero(textos_tiempo)
  # as.Date con tryFormats explota (no da NA) si ningún valor encaja
  # —p. ej. un año «2015»—: se captura y queda NA para esos valores.
  fechas <- tryCatch(
    suppressWarnings(as.Date(textos_tiempo,
      tryFormats = c("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"))),
    error = function(error) rep(as.Date(NA), length(textos_tiempo)))
  # as.POSIXct con tryFormats explota (no da NA) ante una fecha sin
  # hora: se prueba formato a formato, que sí devuelve NA si no encaja.
  momentos <- rep(NA_real_, length(textos_tiempo))
  for (formato in c("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
                    "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
                    "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M",
                    "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z")) {
    falta <- is.na(momentos)
    if (any(falta)) {
      momentos[falta] <- as.numeric(suppressWarnings(
        as.POSIXct(textos_tiempo[falta], tz = "UTC", format = formato)))
    }
  }
  # Con hora manda el momento (varias filas el mismo día se ordenan
  # por su hora); sin hora, la fecha. Si todo el tiempo es numérico,
  # manda el número (un año no se lee como fecha).
  clave_tiempo <- ifelse(!is.na(momentos), momentos / 86400, as.numeric(fechas))
  if (all(textos_tiempo == "" | !is.na(numeros_tiempo)) &&
      any(!is.na(numeros_tiempo))) {
    clave_tiempo <- numeros_tiempo
  }
  if (all(is.na(clave_tiempo))) {
    stop("La columna de tiempo no se lee ni como número (año, mes o ",
         "índice) ni como fecha: revisa esa columna o déjala vacía ",
         "para usar el orden de las filas.")
  }
  ok <- !is.na(valores) & !is.na(clave_tiempo)
  orden <- order(clave_tiempo[ok])
  valores <- valores[ok][orden]
} else {
  valores <- valores[!is.na(valores)]
}
periodo <- $PERIODO; pasos <- $PASOS
serie <- ts(valores, frequency = max(periodo, 1))
mejor <- NULL; mejor_aicc <- Inf; mejor_orden <- c(0, 0, 0)
for (pp in 0:2) for (dd in 0:1) for (qq in 0:2) {  # búsqueda acotada
  candidato <- tryCatch(
    arima(serie, order = c(pp, dd, qq),
          seasonal = if (periodo > 1) list(order = c(1, 0, 0), period = periodo)
                     else list(order = c(0, 0, 0), period = NA)),
    error = function(error) NULL)
  if (is.null(candidato)) next
  k <- length(coef(candidato)) + 1; n <- length(valores)
  aicc <- AIC(candidato) + if (n - k - 1 > 0) 2 * k * (k + 1) / (n - k - 1) else Inf
  if (aicc < mejor_aicc) {
    mejor <- candidato; mejor_aicc <- aicc; mejor_orden <- c(pp, dd, qq)
  }
}
prevision <- predict(mejor, n.ahead = pasos)
residuos <- residuals(mejor)
ljung <- tryCatch(Box.test(residuos, lag = min(10, length(residuos) - 1),
                           type = "Ljung-Box")$p.value,
                  error = function(error) NA)
resultado <- list(
  tabla = data.frame(paso = seq_len(pasos),
                     prevision = as.numeric(prevision$pred),
                     intervalo_min = as.numeric(prevision$pred - 1.96 * prevision$se),
                     intervalo_max = as.numeric(prevision$pred + 1.96 * prevision$se)),
  cifra = c(filas_usadas = length(valores), p = mejor_orden[1], d = mejor_orden[2],
            q = mejor_orden[3], aicc = mejor_aicc,
            desviacion_residuos = sd(residuos), p_ljung_box = ljung,
            prevision_1 = as.numeric(prevision$pred)[1],
            intervalo_min_1 = as.numeric(prevision$pred - 1.96 * prevision$se)[1],
            intervalo_max_1 = as.numeric(prevision$pred + 1.96 * prevision$se)[1]))
""",
        VALOR=_columna_r(p, "columna_valor"),
        TIEMPO=_r_texto(p.get("columna_tiempo") or ""),
        PERIODO=_numero_r(p, "periodo_estacional"),
        PASOS=_numero_r(p, "pasos_prevision"),
    ),
    "potencia": lambda p, semilla: _cuerpo(
        """
diseno <- $DISENO; efecto <- $EFECTO  # en tus unidades, lo pones tú
if (diseno == "proporciones") {
  p1 <- $BASE; p2 <- p1 + efecto
  calculo <- power.prop.test(p1 = p1, p2 = p2, sig.level = $ALFA,
                             power = $POTENCIA)
  n_por_grupo <- ceiling(calculo$n); n_total <- 2 * n_por_grupo
} else {
  tipo <- switch(diseno, dos_grupos = "two.sample", pareado = "paired",
                 una_muestra = "one.sample")
  calculo <- power.t.test(delta = efecto, sd = $DESVIACION, sig.level = $ALFA,
                          power = $POTENCIA, type = tipo)
  n_por_grupo <- ceiling(calculo$n)
  n_total <- if (diseno == "dos_grupos") 2 * n_por_grupo else n_por_grupo
}
resultado <- list(
  tabla = data.frame(diseno = diseno, efecto = efecto,
                     n_por_grupo = n_por_grupo, n_total = n_total,
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(datos), n_por_grupo = n_por_grupo,
            n_total = n_total, potencia = $POTENCIA, alfa = $ALFA))
""",
        DISENO=_texto_r(p, "diseno"),
        EFECTO=_numero_r(p, "efecto"),
        BASE=_numero_r(p, "proporcion_base"),
        ALFA=_numero_r(p, "alfa"),
        POTENCIA=_numero_r(p, "potencia_deseada"),
        DESVIACION=_numero_r(p, "desviacion"),
    ),
}


_GENERADORES.update(
    {
        "mixtos": lambda p, semilla: _cuerpo(
            """
# Modelo mixto con nlme (paquete recomendado que viaja con R):
# nivel propio de cada grupo (intercepto aleatorio), REML.
nombres_x <- $PREDICTORAS
marco <- .marco($RESPUESTA, nombres_x)
ok <- .filas_marco($RESPUESTA, nombres_x)
marco$g <- factor(.col_txt($GRUPO)[ok])  # nivel propio de cada grupo
terminos <- if (length(nombres_x)) paste0("x", seq_along(nombres_x)) else "1"
formula_modelo <- as.formula(paste("y ~", paste(terminos, collapse = " + ")))
modelo <- nlme::lme(formula_modelo, random = ~ 1 | g, data = marco,
                    method = "REML", na.action = na.omit)
coeficientes <- summary(modelo)$tTable
varianzas <- nlme::VarCorr(modelo)
varianza_grupo <- as.numeric(varianzas[1, "Variance"])
varianza_residual <- as.numeric(varianzas[2, "Variance"])
# La tabla nombra la columna real de cada término, no «x1B».
termino_real <- function(t) {
  if (t == "(Intercept)") return("constante")
  indice <- as.integer(sub("^x([0-9]+).*$", "\\\\1", t))
  resto <- sub("^x[0-9]+", "", t)
  if (resto == "") nombres_x[indice]
  else paste0(nombres_x[indice], ": ", resto)
}
resultado <- list(
  tabla = data.frame(termino = vapply(rownames(coeficientes),
                                      termino_real, character(1)),
                     estimacion = coeficientes[, "Value"],
                     error_estandar = coeficientes[, "Std.Error"],
                     estadistico_t = coeficientes[, "t-value"],
                     valor_p = coeficientes[, "p-value"], row.names = NULL,
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(marco), grupos = nlevels(marco$g),
            varianza_grupo = varianza_grupo,
            varianza_residual = varianza_residual,
            proporcion_varianza_grupo = varianza_grupo /
              (varianza_grupo + varianza_residual),
            singular_1_si = as.numeric(varianza_grupo /
              (varianza_grupo + varianza_residual) < 1e-6)))
""",
            RESPUESTA=_columna_r(p, "columna_respuesta"),
            PREDICTORAS=_columnas_r(p, "columnas_predictoras", 0)
            if p.get("columnas_predictoras")
            else "character(0)",
            GRUPO=_columna_r(p, "columna_grupo"),
        ),
        "mediacion": lambda p, semilla: _cuerpo(
            """
x <- .col_num($X); m <- .col_num($M); y <- .col_num($Y)
ok <- .completas(x, m, y)
marco <- data.frame(x = x[ok], m = m[ok], y = y[ok])
camino_a <- coef(lm(m ~ x, data = marco))["x"]
modelo_y <- lm(y ~ x + m, data = marco)
camino_b <- coef(modelo_y)["m"]; directo <- coef(modelo_y)["x"]
total <- coef(lm(y ~ x, data = marco))["x"]
indirecto <- unname(camino_a * camino_b)
remuestreo <- boot::boot(marco, statistic = function(d, i) {
  dd <- d[i, ]
  unname(coef(lm(m ~ x, data = dd))["x"] * coef(lm(y ~ x + m, data = dd))["m"])
}, R = $REPETICIONES)
intervalo <- tryCatch(boot::boot.ci(remuestreo, type = "perc")$percent[4:5],
                      error = function(error) c(NA, NA))
resultado <- list(
  tabla = data.frame(efecto = c("indirecto (pasa por M)", "directo", "total"),
                     estimacion = c(indirecto, unname(directo), unname(total)),
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(marco), efecto_indirecto = indirecto,
            intervalo_min = intervalo[1], intervalo_max = intervalo[2],
            efecto_directo = unname(directo), efecto_total = unname(total),
            proporcion_mediada = indirecto / unname(total)))
""",
            X=_columna_r(p, "columna_x"),
            M=_columna_r(p, "columna_mediadora"),
            Y=_columna_r(p, "columna_y"),
            REPETICIONES=_numero_r(p, "repeticiones"),
        ),
        "clustering": lambda p, semilla: _cuerpo(
            """
nombres <- $COLUMNAS; k <- $K; metodo <- $METODO
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
filas <- which(complete.cases(matriz)); matriz <- matriz[filas, , drop = FALSE]
escalada <- scale(matriz)  # unidades comparables antes de agrupar
if (metodo == "pam") {
  modelo <- cluster::pam(escalada, k = k); segmento <- modelo$clustering
  varianza_explicada <- NA
} else {
  modelo <- kmeans(escalada, centers = k, nstart = 25)
  segmento <- modelo$cluster
  varianza_explicada <- modelo$betweenss / modelo$totss
}
silueta <- cluster::silhouette(segmento, dist(escalada))
resultado <- list(
  tabla = data.frame(fila = filas, segmento = paste("Segmento", segmento),
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = length(filas), segmentos = k,
            silueta_media = mean(silueta[, "sil_width"]),
            varianza_explicada = varianza_explicada))
""",
            COLUMNAS=_columnas_r(p, "columnas", 2),
            K=_numero_r(p, "numero_segmentos"),
            METODO=_texto_r(p, "metodo"),
        ),
        "agrupar_densidad": lambda p, semilla: _cuerpo(
            """
# Agrupar por densidad (DBSCAN) en R base, sin paquetes: una fila es
# núcleo si tiene al menos el mínimo de vecinos a la distancia máxima
# (contándose ella); los grupos crecen en cadena desde los núcleos y
# lo que no alcanza ningún grupo sale marcado «Ruido».
nombres <- $COLUMNAS
distancia_maxima <- $DISTANCIA; minimo_vecinos <- $MINIMO
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
if (!is.matrix(matriz)) matriz <- matrix(matriz, ncol = length(nombres))
filas <- which(complete.cases(matriz))
matriz <- matriz[filas, , drop = FALSE]
if ($IGUALAR == "si") {
  # Igualar escalas, declarado en la pieza: sin esto la columna de
  # cifras grandes aplasta a las demás y la distancia miente.
  matriz <- scale(matriz)
  matriz[!is.finite(matriz)] <- 0
}
distancias <- as.matrix(dist(matriz))
vecinos <- lapply(seq_len(nrow(matriz)), function(i)
  which(distancias[i, ] <= distancia_maxima))
es_nucleo <- lengths(vecinos) >= minimo_vecinos
grupo <- integer(nrow(matriz))  # 0 = todavía sin grupo (ruido si queda)
numero_grupo <- 0L
for (i in seq_len(nrow(matriz))) {
  if (grupo[i] != 0L || !es_nucleo[i]) next
  numero_grupo <- numero_grupo + 1L
  cola <- i; grupo[i] <- numero_grupo
  while (length(cola)) {
    actual <- cola[1]; cola <- cola[-1]
    if (!es_nucleo[actual]) next
    nuevos <- vecinos[[actual]][grupo[vecinos[[actual]]] == 0L]
    grupo[nuevos] <- numero_grupo
    cola <- c(cola, nuevos)
  }
}
etiqueta <- ifelse(grupo == 0L, "Ruido", paste("Grupo", grupo))
# El resultado primero, tras la fila y el identificador que llegue
# (id_alumno y afines se conservan): grupo_dbscan se ve sin tener
# que desplazar la tabla de lado tras las columnas de entrada.
tabla <- data.frame(fila = filas, stringsAsFactors = FALSE,
                    check.names = FALSE)
identificadores <- setdiff(
  grep("(^id(_|$)|_id$)", names(datos), ignore.case = TRUE, value = TRUE),
  c("fila", "grupo_dbscan"))
for (nombre in identificadores) tabla[[nombre]] <- datos[[nombre]][filas]
tabla$grupo_dbscan <- etiqueta
for (j in seq_along(nombres))
  if (!nombres[j] %in% identificadores)
    tabla[[nombres[j]]] <- .col_num(nombres[j])[filas]
cuentas <- table(factor(etiqueta,
  levels = c(if (numero_grupo) paste("Grupo", seq_len(numero_grupo)),
             "Ruido")))
lineas <- paste0(names(cuentas), ": ", as.integer(cuentas),
                 ifelse(cuentas == 1, " fila (", " filas ("),
                 round(100 * as.numeric(cuentas) / length(filas)), " %)")
aviso <- if (numero_grupo == 0L) {
  paste0("Ningún grupo con esta distancia: sube la distancia máxima ",
         "o baja el mínimo de vecinos.")
} else if (numero_grupo == 1L) {
  paste0("Un solo grupo: baja la distancia máxima o sube el mínimo ",
         "de vecinos para separar más.")
} else character(0)
texto <- paste(c("Grupos por densidad (DBSCAN)",
                 paste0(length(filas), " filas · distancia máxima ",
                        sub(".", ",", distancia_maxima, fixed = TRUE),
                        " · mínimo ", minimo_vecinos,
                        " vecinos",
                        if ($IGUALAR == "si") " · escalas igualadas" else ""),
                 lineas, aviso), collapse = "\\n")
resultado <- list(
  tabla = tabla, texto = texto,
  cifra = c(filas_usadas = length(filas), grupos = numero_grupo,
            ruido = sum(grupo == 0L),
            proporcion_ruido = mean(grupo == 0L)))
""",
            COLUMNAS=_columnas_r(p, "columnas", 2),
            DISTANCIA=_numero_r(p, "distancia_maxima"),
            MINIMO=_numero_r(p, "minimo_vecinos"),
            IGUALAR=_texto_r(p, "igualar_escalas"),
        ),
        "arbol_decision": lambda p, semilla: _cuerpo(
            """
# Árbol de decisión en R base, sin paquetes: cortes que más separan
# (Gini al clasificar, suma de cuadrados al predecir una cantidad),
# máximo cuatro preguntas seguidas y hojas con un mínimo de filas.
nombres_x <- $PREDICTORAS; tarea <- $TAREA
nombre_y <- $RESPUESTA; valor_prob <- $VALOR_PROB
y_cruda <- if (tarea == "regresion") .col_num(nombre_y) else .texto(datos[[nombre_y]])
columnas_todas <- lapply(nombres_x, .vector_marco)
# Entrenan las filas completas (respuesta y predictoras). Una fila
# con la respuesta vacía y las predictoras completas es un caso
# nuevo: no entrena ni cuenta en el acierto, pero se predice y
# sale en la tabla con su predicción y su probabilidad.
con_respuesta <- !is.na(y_cruda)
if (tarea == "clasificacion") con_respuesta <- con_respuesta & trimws(y_cruda) != ""
con_predictoras <- rep(TRUE, length(y_cruda))
for (columna in columnas_todas) con_predictoras <- con_predictoras & !is.na(columna)
filas <- which(con_respuesta & con_predictoras)
filas_pred <- which(con_predictoras)
sin_respuesta <- sum(!con_respuesta[filas_pred])
y <- y_cruda[filas]
es_numerica <- vapply(columnas_todas, is.numeric, logical(1))
.convertir_x <- function(columnas) Map(function(columna, numerica)
  if (numerica) as.numeric(columna) else as.character(columna),
  columnas, es_numerica)
columnas_x <- .convertir_x(lapply(columnas_todas,
  function(columna) columna[filas]))
columnas_pred <- .convertir_x(lapply(columnas_todas,
  function(columna) columna[filas_pred]))
n <- length(y)
niveles_y <- if (tarea == "clasificacion") sort(unique(y)) else character(0)
minimo_hoja <- max(2L, min(10L, floor(n / 10)))
.fmt <- function(numero) {
  texto <- formatC(numero, format = "f", digits = 4, decimal.mark = ",",
                   big.mark = ".")
  texto <- sub(",?0+$", "", texto)
  if (texto %in% c("", "-")) "0" else texto
}
.impureza <- function(idx) {
  if (tarea == "regresion") {
    valores <- y[idx]; sum((valores - mean(valores))^2)
  } else {
    cuentas <- table(factor(y[idx], levels = niveles_y))
    length(idx) * (1 - sum((cuentas / length(idx))^2))
  }
}
.hoja <- function(idx) {
  if (tarea == "regresion") {
    list(hoja = TRUE, filas = length(idx), media = mean(y[idx]))
  } else {
    cuentas <- table(factor(y[idx], levels = niveles_y))
    probs <- as.numeric(cuentas) / length(idx); names(probs) <- niveles_y
    list(hoja = TRUE, filas = length(idx),
         prediccion = niveles_y[which.max(probs)], probs = probs)
  }
}
# Mejor corte numérico de una columna, con cuentas acumuladas para
# no recorrer las filas corte a corte.
.corte_numerico <- function(idx, j) {
  valores <- columnas_x[[j]][idx]
  orden <- order(valores); valores <- valores[orden]; filas_ord <- idx[orden]
  posiciones <- which(valores[-length(valores)] < valores[-1])
  posiciones <- posiciones[posiciones >= minimo_hoja &
                             length(idx) - posiciones >= minimo_hoja]
  if (!length(posiciones)) return(NULL)
  if (length(posiciones) > 80)
    posiciones <- unique(round(seq(min(posiciones), max(posiciones),
                                   length.out = 80)))
  posiciones <- posiciones[valores[posiciones] < valores[posiciones + 1]]
  if (!length(posiciones)) return(NULL)
  if (tarea == "regresion") {
    suma <- cumsum(y[filas_ord]); suma2 <- cumsum(y[filas_ord]^2)
    total <- suma[length(suma)]; total2 <- suma2[length(suma2)]
    imp_izq <- suma2[posiciones] - suma[posiciones]^2 / posiciones
    imp_der <- (total2 - suma2[posiciones]) -
      (total - suma[posiciones])^2 / (length(idx) - posiciones)
  } else {
    marcas <- vapply(niveles_y, function(nivel)
      cumsum(y[filas_ord] == nivel), numeric(length(idx)))
    if (!is.matrix(marcas)) marcas <- matrix(marcas, ncol = length(niveles_y))
    cuentas_izq <- marcas[posiciones, , drop = FALSE]
    # Total de cada clase: la última fila acumulada, no la suma de
    # las acumuladas (eso daba cuentas enormes e impureza negativa).
    cuentas_der <- matrix(marcas[nrow(marcas), ],
                          nrow = length(posiciones),
                          ncol = length(niveles_y), byrow = TRUE) - cuentas_izq
    imp_izq <- posiciones * (1 - rowSums((cuentas_izq / posiciones)^2))
    imp_der <- (length(idx) - posiciones) *
      (1 - rowSums((cuentas_der / (length(idx) - posiciones))^2))
  }
  mejor <- which.min(imp_izq + imp_der)
  posicion <- posiciones[mejor]
  list(columna = j, corte = (valores[posicion] + valores[posicion + 1]) / 2,
       nivel = NULL, impureza = imp_izq[mejor] + imp_der[mejor])
}
.corte_categoria <- function(idx, j) {
  valores <- columnas_x[[j]][idx]
  cuentas_nivel <- sort(table(valores), decreasing = TRUE)
  niveles <- names(cuentas_nivel)[cuentas_nivel >= minimo_hoja &
    length(idx) - cuentas_nivel >= minimo_hoja]
  if (length(niveles) > 20) niveles <- niveles[seq_len(20)]
  if (!length(niveles)) return(NULL)
  mejor <- NULL
  for (nivel in niveles) {
    izq <- idx[valores == nivel]; der <- idx[valores != nivel]
    impureza <- .impureza(izq) + .impureza(der)
    if (is.null(mejor) || impureza < mejor$impureza)
      mejor <- list(columna = j, corte = NULL, nivel = nivel,
                    impureza = impureza)
  }
  mejor
}
.construir_arbol <- function(idx, profundidad = 0L) {
  impureza <- .impureza(idx)
  if (profundidad >= 4L || length(idx) < 2 * minimo_hoja || impureza <= 0)
    return(.hoja(idx))
  mejor <- NULL
  for (j in seq_along(columnas_x)) {
    candidato <- if (es_numerica[j]) .corte_numerico(idx, j)
                 else .corte_categoria(idx, j)
    if (!is.null(candidato) &&
        (is.null(mejor) || candidato$impureza < mejor$impureza))
      mejor <- candidato
  }
  # Poda sencilla y declarada: un corte que apenas separa no entra.
  if (is.null(mejor) || impureza - mejor$impureza <= 0.01 * impureza)
    return(.hoja(idx))
  valores <- columnas_x[[mejor$columna]][idx]
  # La rama izquierda cumple la pregunta («¿x < corte?» / «¿x es
  # «nivel»?»): es el SÍ. La derecha es el NO.
  va_izq <- if (!is.null(mejor$corte)) valores < mejor$corte
            else valores == mejor$nivel
  list(hoja = FALSE, columna = mejor$columna, corte = mejor$corte,
       nivel = mejor$nivel, filas = length(idx),
       ganancia = impureza - mejor$impureza,
       si = .construir_arbol(idx[va_izq], profundidad + 1L),
       no = .construir_arbol(idx[!va_izq], profundidad + 1L))
}
.hoja_de <- function(arbol, fila, columnas = columnas_x) {
  while (!arbol$hoja) {
    valor <- columnas[[arbol$columna]][fila]
    va_izq <- if (!is.null(arbol$corte)) valor < arbol$corte
              else valor == arbol$nivel
    arbol <- if (va_izq) arbol$si else arbol$no
  }
  arbol
}
.cuenta <- function(arbol, que) {
  if (arbol$hoja) return(if (que == "hojas") 1L else 0L)
  (if (que == "divisiones") 1L else 0L) +
    .cuenta(arbol$si, que) + .cuenta(arbol$no, que)
}
# Importancia: cuánto de lo que el árbol separa viene de cada
# variable (ganancia de impureza de sus cortes, en % del total).
.importancia <- function(nodo, acumulado) {
  if (nodo$hoja) return(acumulado)
  acumulado[nodo$columna] <- acumulado[nodo$columna] + nodo$ganancia
  .importancia(nodo$no, .importancia(nodo$si, acumulado))
}
# Acierto honesto: árbol de medición sin las filas guardadas.
indices <- sample(seq_len(n), size = max(1, floor(n * (1 - $PROPORCION))))
prueba <- setdiff(seq_len(n), indices)
arbol_medicion <- .construir_arbol(indices)
acierto <- NA_real_; rmse <- NA_real_
if (length(prueba)) {
  hojas_prueba <- lapply(prueba, function(fila) .hoja_de(arbol_medicion, fila))
  if (tarea == "clasificacion") {
    predicho <- vapply(hojas_prueba, function(h) h$prediccion, character(1))
    acierto <- mean(predicho == y[prueba])
  } else {
    predicho <- vapply(hojas_prueba, function(h) h$media, numeric(1))
    rmse <- sqrt(mean((predicho - y[prueba])^2))
  }
}
# Reglas y probabilidad: árbol con todas las filas completas.
# La tabla predice también los casos nuevos sin respuesta.
arbol <- .construir_arbol(seq_len(n))
hojas <- lapply(seq_along(filas_pred),
                function(fila) .hoja_de(arbol, fila, columnas_pred))
.pregunta <- function(nodo) {
  nombre <- nombres_x[nodo$columna]
  if (!is.null(nodo$corte)) paste0("¿", nombre, " < ", .fmt(nodo$corte), "?")
  else paste0("¿", nombre, " es «", nodo$nivel, "»?")
}
.condicion <- function(nodo, rama_si) {
  nombre <- nombres_x[nodo$columna]
  if (!is.null(nodo$corte)) {
    if (rama_si) paste0(nombre, " < ", .fmt(nodo$corte))
    else paste0(nombre, " ≥ ", .fmt(nodo$corte))
  } else if (rama_si) paste0(nombre, " = «", nodo$nivel, "»")
  else paste0(nombre, " ≠ «", nodo$nivel, "»")
}
.reglas <- function(nodo, camino = character(0), sangria = "") {
  if (nodo$hoja) {
    donde <- if (length(camino)) paste(camino, collapse = " y ")
             else "todas las filas"
    if (tarea == "regresion") {
      return(paste0(sangria, "media ", .fmt(nodo$media), " — ", donde,
                    " · ", nodo$filas, " filas"))
    }
    prob <- nodo$probs[[nodo$prediccion]]
    justo <- if (length(niveles_y) == 2 && prob < 0.6) " · justo"
             else if (length(niveles_y) > 2 && prob < 0.5) " · justo" else ""
    return(paste0(sangria, nodo$prediccion, " · ",
                  round(100 * prob), " %", justo, " — ", donde,
                  " · ", nodo$filas, " filas"))
  }
  .anadir <- function(camino, rama_si) {
    # La misma columna puede preguntarse varias veces seguidas: en el
    # camino solo queda la cota que manda, no todas las anteriores.
    clave <- paste(nombres_x[nodo$columna], rama_si)
    camino <- camino[names(camino) != clave]
    nueva <- .condicion(nodo, rama_si); names(nueva) <- clave
    c(camino, nueva)
  }
  c(paste0(sangria, .pregunta(nodo)),
    paste0(sangria, "  SÍ"),
    .reglas(nodo$si, .anadir(camino, TRUE),
            paste0(sangria, "    ")),
    paste0(sangria, "  NO"),
    .reglas(nodo$no, .anadir(camino, FALSE),
            paste0(sangria, "    ")))
}
cabecera <- paste0("Árbol de decisión · ¿", nombre_y, "? (reglas)")
medida <- if (tarea == "clasificacion" && is.finite(acierto)) {
  paste0("acierto en filas guardadas: ", round(100 * acierto), " % (",
         length(prueba), " filas que el árbol de medición no vio)")
} else if (tarea == "regresion" && is.finite(rmse)) {
  paste0("error típico en filas guardadas: ", .fmt(rmse), " (",
         length(prueba), " filas que el árbol de medición no vio)")
} else "sin filas guardadas para medir"
ganancias <- .importancia(arbol, numeric(length(nombres_x)))
importancia <- if (sum(ganancias) > 0) {
  orden <- order(ganancias, decreasing = TRUE)
  c("Importancia de cada variable (cuánto separa en el árbol):",
    paste0("  ", nombres_x[orden], ": ",
           vapply(100 * ganancias[orden] / sum(ganancias),
                  function(pct) .fmt(round(pct, 1)), character(1)),
           " %"))
} else "Importancia de cada variable: ninguna separa en este árbol."
texto <- paste(c(cabecera,
                 paste0(n, " filas · ", medida,
                        if (tarea == "clasificacion")
                          " · reglas y probabilidad con las "
                        else " · reglas con las ", n,
                        " filas completas",
                        if (sin_respuesta > 0)
                          paste0(" · ", sin_respuesta,
                                 if (sin_respuesta == 1)
                                   " fila sin respuesta, predicha"
                                 else " filas sin respuesta, predichas",
                                 " sin entrenar con ",
                                 if (sin_respuesta == 1) "ella" else "ellas")
                        else ""),
                 importancia,
                 .reglas(arbol)), collapse = "\\n")
if (tarea == "clasificacion") {
  referencia <- trimws(valor_prob)
  if (!nzchar(referencia)) {
    referencia <- if ("sí" %in% niveles_y) "sí"
                  else names(sort(table(y), decreasing = TRUE))[1]
  }
  if (!referencia %in% niveles_y)
    stop(paste0("El valor «", referencia, "» no aparece en «", nombre_y,
                "» (hay: ", paste(niveles_y, collapse = ", "), ")."))
  slug <- tolower(referencia)
  slug <- chartr("áéíóúüñ", "aeiouun", slug)
  slug <- gsub("^_+|_+$", "", gsub("[^a-z0-9]+", "_", slug))
  if (!nzchar(slug)) slug <- "valor"
} else {
  slug <- NULL
}
# El identificador que llegue (id_alumno y afines) se conserva tras
# la fila, sin tener que elegirlo como predictora.
tabla <- data.frame(fila = filas_pred, stringsAsFactors = FALSE,
                    check.names = FALSE)
identificadores <- setdiff(
  grep("(^id(_|$)|_id$)", names(datos), ignore.case = TRUE, value = TRUE),
  c("fila", "prediccion_arbol"))
for (nombre in identificadores) tabla[[nombre]] <- datos[[nombre]][filas_pred]
if (tarea == "clasificacion") {
  tabla$prediccion_arbol <- vapply(hojas, function(h) h$prediccion, character(1))
  tabla[[paste0("probabilidad_", slug)]] <-
    vapply(hojas, function(h) h$probs[[referencia]], numeric(1))
} else {
  tabla$prediccion_arbol <- vapply(hojas, function(h) h$media, numeric(1))
}
resultado <- list(
  tabla = tabla, texto = texto,
  cifra = c(filas_usadas = n, filas_prueba = length(prueba),
            filas_sin_respuesta = sin_respuesta,
            filas_predichas = length(filas_pred),
            divisiones = .cuenta(arbol, "divisiones"),
            hojas = .cuenta(arbol, "hojas"),
            acierto_fuera_muestra = acierto,
            rmse_fuera_muestra = rmse))
""",
            RESPUESTA=_columna_r(p, "columna_respuesta"),
            PREDICTORAS=_columnas_r(p, "columnas_predictoras"),
            TAREA=_texto_r(p, "tarea"),
            PROPORCION=_numero_r(p, "proporcion_prueba"),
            VALOR_PROB=_exito_r(p, "valor_probabilidad"),
        ),
        "pca": lambda p, semilla: _cuerpo(
            """
nombres <- $COLUMNAS
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
matriz <- matriz[complete.cases(matriz), , drop = FALSE]
modelo <- prcomp(matriz, center = TRUE, scale. = $ESCALAR)
varianza <- modelo$sdev^2 / sum(modelo$sdev^2)
acumulada <- cumsum(varianza)
cargas <- modelo$rotation
resultado <- list(
  tabla = data.frame(
    componente = rep(colnames(cargas), each = nrow(cargas)),
    columna = rep(rownames(cargas), times = ncol(cargas)),
    carga = as.numeric(cargas),
    varianza_explicada = rep(varianza, each = nrow(cargas)),
    stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(matriz), columnas = length(nombres),
            varianza_pc1 = varianza[1],
            componentes_para_80 = which(acumulada >= 0.8)[1]))
""",
            COLUMNAS=_columnas_r(p, "columnas", 2),
            ESCALAR="TRUE" if p.get("escalar") == "si" else "FALSE",
        ),
        "mide_bien": lambda p, semilla: _cuerpo(
            """
nombres <- $ITEMS
matriz <- sapply(nombres, function(nombre) .col_num(nombre))
matriz <- matriz[complete.cases(matriz), , drop = FALSE]
alfa_de <- function(m) {
  k <- ncol(m)
  if (k < 2) return(NA)
  k / (k - 1) * (1 - sum(apply(m, 2, var)) / var(rowSums(m)))
}
alfa <- alfa_de(matriz)
total <- rowSums(matriz)
resultado <- list(
  tabla = data.frame(
    pregunta = nombres, media = colMeans(matriz),
    desviacion = apply(matriz, 2, sd),
    correlacion_con_el_resto = sapply(seq_along(nombres), function(i)
      cor(matriz[, i], total - matriz[, i])),
    alfa_si_se_quita = sapply(seq_along(nombres), function(i)
      alfa_de(matriz[, -i, drop = FALSE])),
    stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(matriz), preguntas = length(nombres), alfa = alfa))
""",
            ITEMS=_columnas_r(p, "columnas_items", 2),
        ),
        "supervivencia": lambda p, semilla: _cuerpo(
            """
tiempo <- .col_num($TIEMPO); evento <- .col_txt($EVENTO)
grupo <- $GRUPO; nombres_x <- $PREDICTORAS
grupo_valores <- if (nzchar(grupo)) .col_txt(grupo) else rep("todas", length(tiempo))
ok <- .completas(tiempo, evento, grupo_valores)
tiempo <- tiempo[ok]; evento_si <- as.integer(evento[ok] == $EXITO)
grupo_valores <- grupo_valores[ok]
objeto <- survival::Surv(tiempo, evento_si)
ajuste <- survival::survfit(objeto ~ grupo_valores)
niveles <- sort(unique(grupo_valores))
medianas <- sapply(niveles, function(nivel) {
  sub <- grupo_valores == nivel
  resumen <- summary(survival::survfit(survival::Surv(tiempo[sub], evento_si[sub]) ~ 1))$table
  c(mediana = unname(resumen["median"]),
    intervalo_min = unname(resumen["0.95LCL"]),
    intervalo_max = unname(resumen["0.95UCL"]))
})
tabla <- data.frame(grupo = niveles, mediana = medianas["mediana", ],
                    intervalo_min = medianas["intervalo_min", ],
                    intervalo_max = medianas["intervalo_max", ],
                    filas = as.integer(table(grupo_valores)),
                    stringsAsFactors = FALSE)
p_logrank <- NA; concordancia <- NA
if (length(niveles) > 1) {
  p_logrank <- 1 - pchisq(survival::survdiff(objeto ~ grupo_valores)$chisq,
                          length(niveles) - 1)
}
if (length(nombres_x) > 0) {  # Cox: qué explica el riesgo
  marco <- .marco($TIEMPO, nombres_x)
  marco$tiempo <- marco$y
  marco$evento <- as.integer(.col_txt($EVENTO)[.filas_marco($TIEMPO, nombres_x)] == $EXITO)
  marco$y <- NULL
  formula_cox <- as.formula(paste("survival::Surv(tiempo, evento) ~",
                                  paste0("x", seq_along(nombres_x), collapse = " + ")))
  modelo_cox <- survival::coxph(formula_cox, data = marco)
  tabla <- .coef(modelo_cox)
  tabla$razon_riesgo <- exp(tabla$estimacion)
  concordancia <- summary(modelo_cox)$concordance[1]
}
resultado <- list(
  tabla = tabla,
  cifra = c(filas_usadas = length(tiempo), sucesos = sum(evento_si),
            siguen_activos = sum(evento_si == 0), p_logrank = p_logrank,
            concordancia_cox = concordancia))
""",
            TIEMPO=_columna_r(p, "columna_tiempo"),
            EVENTO=_columna_r(p, "columna_evento"),
            EXITO=_exito_r(p, "valor_evento"),
            GRUPO=_r_texto(p.get("columna_grupo") or ""),
            PREDICTORAS=_columnas_r(p, "columnas_predictoras", 0)
            if p.get("columnas_predictoras")
            else "character(0)",
        ),
        "control_proceso": lambda p, semilla: _cuerpo(
            """
valores <- .col_num($VALOR); valores <- valores[!is.na(valores)]
m <- $SUBGRUPO
a2 <- c(1.880, 1.023, 0.729, 0.577, 0.483, 0.419, 0.373, 0.337, 0.308)
d2 <- c(1.128, 1.693, 2.059, 2.326, 2.534, 2.704, 2.847, 2.970, 3.078)
if (m > 1) {
  grupos <- floor(length(valores) / m)
  matriz <- matrix(valores[seq_len(grupos * m)], nrow = grupos, byrow = TRUE)
  puntos <- rowMeans(matriz); rangos <- apply(matriz, 1, function(f) max(f) - min(f))
  centro <- mean(puntos); sigma <- mean(rangos) / d2[m - 1]
  limite_superior_control <- centro + a2[m - 1] * mean(rangos)
  limite_inferior_control <- centro - a2[m - 1] * mean(rangos)
} else {
  puntos <- valores; centro <- mean(puntos)
  sigma <- mean(abs(diff(puntos))) / 1.128
  limite_superior_control <- centro + 3 * sigma
  limite_inferior_control <- centro - 3 * sigma
}
tolerancia_inferior <- $TOL_INF; tolerancia_superior <- $TOL_SUP
cp <- NA; cpk <- NA
if (is.finite(tolerancia_inferior) && is.finite(tolerancia_superior) && sigma > 0) {
  cp <- (tolerancia_superior - tolerancia_inferior) / (6 * sigma)
  cpk <- min(tolerancia_superior - centro, centro - tolerancia_inferior) / (3 * sigma)
}
resultado <- list(
  tabla = data.frame(punto = seq_along(puntos), valor = puntos, centro = centro,
                     limite_inferior_control = limite_inferior_control,
                     limite_superior_control = limite_superior_control,
                     fuera_de_control = as.integer(
                       puntos < limite_inferior_control |
                       puntos > limite_superior_control)),
  cifra = c(filas_usadas = length(valores), centro = centro, sigma = sigma,
            limite_inferior_control = limite_inferior_control,
            limite_superior_control = limite_superior_control,
            fuera_de_control = sum(puntos < limite_inferior_control |
                                   puntos > limite_superior_control),
            cp = cp, cpk = cpk))
""",
            VALOR=_columna_r(p, "columna_valor"),
            SUBGRUPO=_numero_r(p, "tamano_subgrupo"),
            TOL_INF=_numero_r(p, "limite_inferior"),
            TOL_SUP=_numero_r(p, "limite_superior"),
        ),
        "benford": lambda p, semilla: _cuerpo(
            """
valores <- .col_num($VALOR)
valores <- valores[!is.na(valores) & valores > 0]
digito <- pmin(9, floor(valores / 10^floor(log10(valores))))
observados <- as.integer(table(factor(digito, levels = 1:9)))
esperada <- log10(1 + 1 / (1:9)); esperados <- esperada * length(valores)
chi <- sum((observados - esperados)^2 / esperados)
resultado <- list(
  tabla = data.frame(digito = 1:9, observados = observados,
                     proporcion = observados / length(valores),
                     esperada = esperada),
  cifra = c(filas_usadas = length(valores), chi_cuadrado = chi,
            p_valor = pchisq(chi, df = 8, lower.tail = FALSE),
            desviacion_media = mean(abs(observados / length(valores) - esperada))))
""",
            VALOR=_columna_r(p, "columna_valor"),
        ),
        "muestra_auditoria": lambda p, semilla: _cuerpo(
            """
poblacion <- $POBLACION
if (!is.finite(poblacion)) poblacion <- nrow(datos)
error_tolerable <- $TOLERABLE; riesgo <- $RIESGO
errores <- $ERRORES; muestra_revisada <- $MUESTRA
# Aproximación binomial (conservadora): límite superior del error con
# «errores» hallados en n revisados, al riesgo declarado.
limite_superior <- function(n, errores) {
  ifelse(n <= errores, 1, qbeta(1 - riesgo, errores + 1, n - errores))
}
candidatas <- seq_len(min(poblacion, 100000))
cumplen <- candidatas[limite_superior(candidatas, errores) <= error_tolerable]
muestra_necesaria <- if (length(cumplen)) cumplen[1] else poblacion
muestra_conclusion <- if (is.finite(muestra_revisada)) {
  muestra_revisada
} else {
  muestra_necesaria
}
limite <- limite_superior(muestra_conclusion, errores)
resultado <- list(
  tabla = data.frame(
    concepto = c("población", "muestra necesaria", "errores encontrados",
                 "límite superior de error"),
    valor = c(poblacion, muestra_necesaria, errores, limite),
    stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(datos), poblacion = poblacion,
            muestra_necesaria = muestra_necesaria,
            limite_superior_error = limite,
            dentro_de_tolerancia_1_si = as.numeric(limite <= error_tolerable)))
""",
            POBLACION=_numero_r(p, "poblacion"),
            TOLERABLE=_numero_r(p, "error_tolerable"),
            RIESGO=_numero_r(p, "riesgo"),
            ERRORES=_numero_r(p, "errores_encontrados"),
            MUESTRA=_numero_r(p, "tamano_muestra"),
        ),
        "meta_analisis": lambda p, semilla: _cuerpo(
            """
# Meta-análisis en R base: efecto común ponderado por 1/(se^2+tau2).
# FE supone tau2=0; DL estima tau2 por momentos (DerSimonian-Laird);
# REML maximiza la verosimilitud restringida con optimize().
efecto <- .col_num($EFECTO); error_estandar <- .col_num($ERROR)
estudio <- $ESTUDIO
nombres <- if (nzchar(estudio)) .col_txt(estudio) else paste("Estudio", seq_along(efecto))
ok <- .completas(efecto, error_estandar, nombres)
efecto <- efecto[ok]; error_estandar <- error_estandar[ok]; nombres <- nombres[ok]
k <- length(efecto); varianza <- error_estandar^2; metodo <- $METODO
pesos_fe <- 1 / varianza
media_fe <- sum(pesos_fe * efecto) / sum(pesos_fe)
Q <- sum(pesos_fe * (efecto - media_fe)^2)
tau2 <- 0
if (metodo == "DL") {
  C <- sum(pesos_fe) - sum(pesos_fe^2) / sum(pesos_fe)
  tau2 <- max(0, (Q - (k - 1)) / C)
} else if (metodo == "REML") {
  neg_reml <- function(t2) {
    w <- 1 / (varianza + t2); media <- sum(w * efecto) / sum(w)
    0.5 * (sum(log(varianza + t2)) + log(sum(w)) +
           sum(w * (efecto - media)^2))
  }
  tope <- max(1, 10 * (var(efecto) + mean(varianza)))
  optimo <- optimize(neg_reml, interval = c(0, tope))
  tau2 <- if (neg_reml(0) <= optimo$objective) 0 else optimo$minimum
}
pesos <- 1 / (varianza + tau2)
estimacion <- sum(pesos * efecto) / sum(pesos)
error_comun <- sqrt(1 / sum(pesos))
z <- estimacion / error_comun
i2 <- if (Q > 0) max(0, 100 * (Q - (k - 1)) / Q) else 0
resultado <- list(
  tabla = data.frame(estudio = nombres, efecto = efecto,
                     error_estandar = error_estandar,
                     peso = 100 * pesos / sum(pesos),
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = k,
            estimacion_comun = estimacion,
            intervalo_min = estimacion - 1.96 * error_comun,
            intervalo_max = estimacion + 1.96 * error_comun,
            p_valor = 2 * pnorm(-abs(z)), tau2 = tau2, i2 = i2,
            p_heterogeneidad = pchisq(Q, df = k - 1, lower.tail = FALSE)))
""",
            EFECTO=_columna_r(p, "columna_efecto"),
            ERROR=_columna_r(p, "columna_error_estandar"),
            ESTUDIO=_r_texto(p.get("columna_estudio") or ""),
            METODO=_texto_r(p, "metodo"),
        ),
        "red_relaciones": lambda p, semilla: _cuerpo(
            """
# Red de relaciones en R base: matriz de adyacencia, grado,
# intermediación (Brandes), densidad y componentes por búsqueda.
origen <- .col_txt($ORIGEN); destino <- .col_txt($DESTINO)
peso_columna <- $PESO
peso <- if (nzchar(peso_columna)) .col_num(peso_columna) else rep(1, length(origen))
ok <- .completas(origen, destino, peso)
aristas <- aggregate(peso[ok],
                     by = list(origen = origen[ok], destino = destino[ok]),
                     FUN = sum)
names(aristas)[3] <- "peso"
dirigido <- $DIRIGIDO
nodos <- sort(unique(c(aristas$origen, aristas$destino)))
n <- length(nodos)
adyacencia <- matrix(0, n, n, dimnames = list(nodos, nodos))
for (i in seq_len(nrow(aristas))) {
  adyacencia[aristas$origen[i], aristas$destino[i]] <-
    adyacencia[aristas$origen[i], aristas$destino[i]] + aristas$peso[i]
  if (!dirigido)
    adyacencia[aristas$destino[i], aristas$origen[i]] <-
      adyacencia[aristas$destino[i], aristas$origen[i]] + aristas$peso[i]
}
grado <- rowSums(adyacencia != 0) + colSums(adyacencia != 0) -
  ifelse(diag(adyacencia) != 0, 1, 0)
# Brandes sin pesos: caminos más cortos por BFS desde cada nodo.
intermediacion <- setNames(rep(0, n), nodos)
vecinos_de <- function(v) setdiff(which(adyacencia[v, ] != 0), v)
for (fuente in seq_len(n)) {
  pila <- c(); predecesores <- vector("list", n)
  sigma <- rep(0, n); sigma[fuente] <- 1
  distancia <- rep(-1, n); distancia[fuente] <- 0
  cola <- fuente
  while (length(cola)) {
    v <- cola[1]; cola <- cola[-1]; pila <- c(pila, v)
    for (w in vecinos_de(v)) {
      if (distancia[w] < 0) { distancia[w] <- distancia[v] + 1; cola <- c(cola, w) }
      if (distancia[w] == distancia[v] + 1) {
        sigma[w] <- sigma[w] + sigma[v]
        predecesores[[w]] <- c(predecesores[[w]], v)
      }
    }
  }
  delta <- rep(0, n)
  for (w in rev(pila)) {
    for (v in predecesores[[w]])
      delta[v] <- delta[v] + (sigma[v] / sigma[w]) * (1 + delta[w])
    if (w != fuente) intermediacion[w] <- intermediacion[w] + delta[w]
  }
}
if (!dirigido) intermediacion <- intermediacion / 2
# Componentes (sin dirección para contarlas).
vistos <- rep(FALSE, n); componentes <- 0
for (v in seq_len(n)) if (!vistos[v]) {
  componentes <- componentes + 1; cola <- v; vistos[v] <- TRUE
  while (length(cola)) {
    actual <- cola[1]; cola <- cola[-1]
    enlazados <- which(adyacencia[actual, ] != 0 | adyacencia[, actual] != 0)
    nuevos <- enlazados[!vistos[enlazados]]
    vistos[nuevos] <- TRUE; cola <- c(cola, nuevos)
  }
}
autobucles <- sum(diag(adyacencia) != 0)
sin_diagonal <- adyacencia; diag(sin_diagonal) <- 0
relaciones <- sum(sin_diagonal != 0)
if (!dirigido) relaciones <- relaciones / 2
densidad <- if (n > 1) relaciones / (if (dirigido) n * (n - 1) else n * (n - 1) / 2) else 0
resultado <- list(
  tabla = data.frame(nodo = nodos, grado = as.numeric(grado),
                     intermediacion = as.numeric(intermediacion),
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = sum(ok), nodos = n,
            relaciones = relaciones, densidad = densidad,
            autobucles = autobucles,
            componentes = componentes))
""",
            ORIGEN=_columna_r(p, "columna_origen"),
            DESTINO=_columna_r(p, "columna_destino"),
            PESO=_r_texto(p.get("columna_peso") or ""),
            DIRIGIDO="TRUE" if p.get("dirigido") == "si" else "FALSE",
        ),
        "factorial": lambda p, semilla: _cuerpo(
            """
# Comodín declarado: la rotación y el número de factores son tu
# decisión experta. Ejemplo comentado para «Mi código R»:
#   items <- datos[, $ITEMS]
#   ajuste <- psych::fa(items, nfactors = 2, rotate = "oblimin")
#   ajuste$loadings; ajuste$communalities
resultado <- list(
  tabla = data.frame(concepto = "comodín: análisis factorial",
                     detalle = "edita este código en «Mi código R»",
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(datos)))
""",
            ITEMS=_columnas_r(p, "columnas_items", 3),
        ),
        "bayes": lambda p, semilla: _cuerpo(
            """
# Comodín declarado: la distribución previa (prior) es tu decisión.
# Ejemplo comentado para «Mi código R»:
#   a <- datos[[$VALOR]][datos[[$GRUPO]] == "A"]
#   b <- datos[[$VALOR]][datos[[$GRUPO]] == "B"]
#   BayesFactor::ttestBF(b, a, rscale = 0.707)
resultado <- list(
  tabla = data.frame(concepto = "comodín: factor de Bayes",
                     detalle = "edita este código en «Mi código R»",
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(datos)))
""",
            VALOR=_columna_r(p, "columna_valor"),
            GRUPO=_columna_r(p, "columna_grupo"),
        ),
        "mapa": lambda p, semilla: _cuerpo(
            """
# Comodín declarado: falta cartografía con licencia para tus zonas.
# Agregar por zona sí se cubre con «Agrupar y resumir». Con una
# fuente geográfica tuya, el ejemplo sería:
#   zonas <- sf::st_read("tus-zonas.geojson")
#   leaflet::leaflet(zonas) |> leaflet::addPolygons()
resultado <- list(
  tabla = data.frame(concepto = "comodín: mapa por zona",
                     detalle = "sin fuente geográfica no se promete mapa",
                     stringsAsFactors = FALSE),
  cifra = c(filas_usadas = nrow(datos)))
""",
        ),
    }
)


def _hueco(entrada: dict) -> str:
    return entrada["id"].removeprefix("variante_").removeprefix("comodin_")


def codigo_r_estadistico(
    tipo: str, parametros: dict | None = None, semilla: int = SEMILLA_DEFECTO_ESTADISTICA
) -> str:
    """Código R visible de una pieza, variante o comodín.

    Args:
        tipo: id del catálogo (``"variante_anova"``) o hueco sin
            prefijo (``"anova"``).
        parametros: valores de los ``campos`` de la entrada; lo que
            falte lleva el defecto declarado o marcador comentado.
        semilla: semilla visible para lo aleatorio.

    Returns:
        Guion R ``datos`` -> ``resultado`` list(tabla, cifra). En
        tanda 3 usa ``paquete::`` aunque la pieza aún no esté
        disponible hasta fijar versión y huella del binario CRAN.

    Raises:
        TypeError: si tipo, parámetros o semilla no tienen el tipo debido.
        ValueError: si el tipo no existe o un parámetro no vale.
    """
    entrada = entrada_estadistica(tipo)
    semilla = _validar_semilla(semilla)
    resueltos = _resolver_parametros(entrada, parametros, estricto=False)
    avisos = "\n".join(f"# Aviso: {aviso}" for aviso in entrada["avisos_interpretacion"])
    cabecera = _PRELUDIO_R.safe_substitute(
        TITULO=entrada["titulo"],
        DESCRIPCION=entrada["descripcion"],
        PAQUETE=entrada["paquete"],
        ORIGEN={
            "base": "R base",
            "recomendado": "viaja con R",
            "cran_cerrado": "CRAN, binario fijado pendiente",
            "comodin_cran": "comodín, caso muy específico",
        }[entrada["origen_paquete"]],
        AVISOS=avisos,
        SEMILLA=semilla,
        NUMERO=CODIGO_R_NUMERO,
    )
    cuerpo = _GENERADORES[_hueco(entrada)](resueltos, semilla)
    return cabecera + cuerpo + _CIERRE_R


