# ENUT 2024: contraste FORMAL mujeres - hombres con diseno muestral (R survey).
#
# Sustituye la diferencia aproximada bajo independencia: aqui la varianza de
# la diferencia incluye la covarianza entre dominios que comparten estratos y
# UPM (svyby(..., covmat=TRUE) + svycontrast). NO son cifras publicadas por
# INEGI. Insumo local (NO versionar): base_minima_enut_2024_para_R.csv.
#
# Uso, desde la raiz del repositorio:
#   Rscript 03_ETL/contrastar_sexo_enut_2024_R.R
# Prueba con otro insumo (p. ej. sintetico):
#   Rscript 03_ETL/contrastar_sexo_enut_2024_R.R <insumo.csv> <salida.csv> <n_esperado> [<24_estimaciones.csv>]

userlib <- file.path(Sys.getenv("USERPROFILE"), "R", "library")
if (nzchar(Sys.getenv("USERPROFILE")) && dir.exists(userlib)) .libPaths(c(userlib, .libPaths()))
if (!requireNamespace("survey", quietly=TRUE)) stop("Falta paquete survey en R.")

dir_enut <- file.path("08_DOCUMENTACION", "auditorias", "ENUT_2024")
args <- commandArgs(trailingOnly=TRUE)
src <- if (length(args) >= 1) args[1] else file.path(dir_enut, "base_minima_enut_2024_para_R.csv")
out <- if (length(args) >= 2) args[2] else file.path(dir_enut, "contrastes_sexo_enut_2024.csv")
n_expected <- if (length(args) >= 3) as.integer(args[3]) else 74053L
ref24 <- if (length(args) >= 4) args[4] else file.path(dir_enut, "indicadores_cuidados_ponderados_preliminares.csv")
if (!file.exists(src)) stop(paste("No existe insumo:", src))

d <- read.csv(src, stringsAsFactors=FALSE,
              colClasses=c(sexo="character", est_dis="character",
                           upm_dis="character", fac_per="numeric"),
              check.names=FALSE)
vars <- c("cuid_esp_int_hog_sin_cp", "cuid_esp_int_hog_con_cp",
          "trab_no_rem_cuid_hog", "cuid_esp_disc_enf")
if (nrow(d) != n_expected) stop("Cantidad inesperada de registros")
if (!identical(sort(unique(d$sexo)), c("1", "2"))) stop("Codigos sexo inesperados")
if (any(!is.finite(d$fac_per) | d$fac_per <= 0)) stop("FAC_PER invalido")
for (v in vars) {
  d[[v]] <- as.numeric(d[[v]])
  if (any(!is.finite(d[[v]]) | d[[v]] < 0)) stop(paste("Tiempo invalido", v))
  d[[paste0("positivo_", v)]] <- as.integer(d[[v]] > 0)
}
d$sexo <- factor(d$sexo, levels=c("1", "2"), labels=c("hombres", "mujeres"))

# Mismo diseno que estimar_cuidados_enut_2024_R.R: muestra COMPLETA.
options(survey.lonely.psu="fail")
design <- survey::svydesign(ids=~upm_dis, strata=~est_dis, weights=~fac_per,
                            nest=TRUE, data=d)
df_total <- survey::degf(design)
if (df_total <= 0) stop("Grados de libertad no positivos")

# Contraste lineal mujeres - hombres y razon mujeres/hombres (delta).
contrast_rows <- function(by_obj, variable, measure, scale) {
  est <- stats::coef(by_obj)
  V <- stats::vcov(by_obj)
  if (!all(c("hombres", "mujeres") %in% names(est))) stop("Grupos ausentes en svyby")
  diff <- survey::svycontrast(by_obj, c(mujeres=1, hombres=-1))
  rat  <- survey::svycontrast(by_obj, quote(mujeres / hombres))
  d_est <- as.numeric(stats::coef(diff)) * scale
  d_se  <- as.numeric(survey::SE(diff)) * scale
  se_m <- sqrt(V["mujeres", "mujeres"]) * scale
  se_h <- sqrt(V["hombres", "hombres"]) * scale
  cov_mh <- V["mujeres", "hombres"] * scale^2
  se_indep <- sqrt(se_m^2 + se_h^2)
  tcrit <- stats::qt(0.975, df=df_total)
  tval <- d_est / d_se
  data.frame(
    variable=variable, medida=measure,
    estimacion_mujeres=as.numeric(est["mujeres"]) * scale,
    estimacion_hombres=as.numeric(est["hombres"]) * scale,
    ee_mujeres=se_m, ee_hombres=se_h, covarianza_mh=cov_mh,
    correlacion_mh=cov_mh / (se_m * se_h),
    diferencia_m_menos_h=d_est, ee_diferencia_diseno=d_se,
    ee_diferencia_bajo_independencia=se_indep,
    razon_ee_diseno_vs_independencia=d_se / se_indep,
    lim_inf_95=d_est - tcrit * d_se, lim_sup_95=d_est + tcrit * d_se,
    t=tval, grados_libertad=df_total,
    p_valor=2 * stats::pt(-abs(tval), df=df_total),
    razon_m_sobre_h=as.numeric(stats::coef(rat)),
    ee_razon=as.numeric(survey::SE(rat)),
    razon_lim_inf_95=as.numeric(stats::coef(rat)) - tcrit * as.numeric(survey::SE(rat)),
    razon_lim_sup_95=as.numeric(stats::coef(rat)) + tcrit * as.numeric(survey::SE(rat)),
    stringsAsFactors=FALSE)
}

rows <- list()
for (v in vars) {
  pos <- paste0("positivo_", v)
  # Participacion (% de personas de 12+ con tiempo > 0).
  bp <- survey::svyby(stats::as.formula(paste0("~", pos)), ~sexo, design,
                      survey::svymean, covmat=TRUE, keep.var=TRUE)
  rows[[length(rows) + 1L]] <- contrast_rows(bp, v, "participacion_porcentaje", 100)
  # Media condicional (solo quienes registran actividad): razon de totales.
  br <- survey::svyby(stats::as.formula(paste0("~", v)), ~sexo, design,
                      survey::svyratio, denominator=stats::as.formula(paste0("~", pos)),
                      covmat=TRUE, keep.var=TRUE)
  rows[[length(rows) + 1L]] <- contrast_rows(br, v, "media_condicional_unidad_original", 1)
}
res <- do.call(rbind, rows)
# Ocho contrastes simultaneos: ajuste de Holm (control FWER) ademas de p crudo.
res$p_valor_holm <- stats::p.adjust(res$p_valor, method="holm")
res$significativo_holm_5pct <- res$p_valor_holm < 0.05
res$calculo <- "R_survey_svyby_covmat_svycontrast"
res$version_survey <- as.character(utils::packageVersion("survey"))

# Coherencia con las 24 estimaciones ya reproducidas R/Python (si existen).
if (file.exists(ref24)) {
  r24 <- read.csv(ref24, stringsAsFactors=FALSE)
  max_gap <- 0
  for (i in seq_len(nrow(res))) {
    for (g in c("mujeres", "hombres")) {
      ref <- r24[r24$grupo == g & r24$variable == res$variable[i] &
                 r24$medida == res$medida[i], ]
      if (nrow(ref) != 1) stop("Referencia 24 estimaciones incompleta")
      e <- res[[paste0("estimacion_", g)]][i]; s <- res[[paste0("ee_", g)]][i]
      max_gap <- max(max_gap, abs(e - ref$estimacion), abs(s - ref$error_estandar))
    }
  }
  if (max_gap > 1e-8) stop(paste("Discrepancia con 24 estimaciones:", max_gap))
  cat("COHERENCIA con las 24 estimaciones previas: diferencia maxima", max_gap, "\n")
} else {
  cat("AVISO: no se encontro", ref24, "; se omite la comprobacion de coherencia.\n")
}

dir.create(dirname(out), recursive=TRUE, showWarnings=FALSE)
utils::write.csv(res, out, row.names=FALSE, fileEncoding="UTF-8")
print(res[, c("variable", "medida", "diferencia_m_menos_h", "ee_diferencia_diseno",
              "ee_diferencia_bajo_independencia", "p_valor_holm")], digits=4)
cat("CONTRASTES COMPLETADOS:", nrow(res), "; gl =", df_total, "\n")
cat("REPORTE:", out, "\n")
cat("ESTADO: estimaciones propias con diseno; NO cifras publicadas por INEGI.\n")
