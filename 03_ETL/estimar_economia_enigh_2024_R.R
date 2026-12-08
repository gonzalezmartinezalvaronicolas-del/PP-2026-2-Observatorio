# ENIGH 2024: estimaciones PONDERADAS con diseno muestral (R survey).
#
# Montos del concentrado: pesos TRIMESTRALES por hogar (INEGI, Descripcion de
# la base de datos ENIGH 2024 NS, p. 12). Diseno como en la guia INEGI de
# calculo de precisiones: ids=~upm, strata=~est_dis, weights=~factor.
# Control de calidad: total de hogares y medias nacionales de ingreso corriente
# y gasto corriente monetario frente a las cifras publicadas por INEGI.
# NO son cifras publicadas por INEGI (salvo los controles nacionales).
#
# Uso: Rscript 03_ETL/estimar_economia_enigh_2024_R.R
#      Rscript 03_ETL/estimar_economia_enigh_2024_R.R <insumo.csv> <salida.csv> <n_esperado> [sin_control]

userlib <- file.path(Sys.getenv("USERPROFILE"), "R", "library")
if (nzchar(Sys.getenv("USERPROFILE")) && dir.exists(userlib)) .libPaths(c(userlib, .libPaths()))
if (!requireNamespace("survey", quietly=TRUE)) stop("Falta paquete survey en R.")

dir_enigh <- file.path("08_DOCUMENTACION", "auditorias", "ENIGH_2024")
args <- commandArgs(trailingOnly=TRUE)
src <- if (length(args) >= 1) args[1] else file.path(dir_enigh, "base_minima_enigh_2024_para_R.csv")
out <- if (length(args) >= 2) args[2] else file.path(dir_enigh, "economia_hogares_ponderada_enigh_2024.csv")
n_expected <- if (length(args) >= 3) as.integer(args[3]) else 91414L
check_official <- !(length(args) >= 4 && args[4] == "sin_control")
if (!file.exists(src)) stop(paste("No existe insumo:", src))

d <- read.csv(src, stringsAsFactors=FALSE,
              colClasses=c(est_dis="character", upm="character"))
money <- c(ingreso_corriente="ing_cor", gasto_monetario="gasto_mon",
           gasto_salud="salud", gasto_alimentacion="alimentos",
           gasto_rubro_cuidados="cuidados")
groups <- c(alguna_dificultad_grave="grave_alguna",
            dificultad_grave_recordar_concentrarse="grave_apren",
            dificultad_grave_hablar_comunicarse="grave_habla",
            dificultad_grave_actividades_cotidianas="grave_acti")
if (nrow(d) != n_expected) stop("Cantidad inesperada de hogares")
for (v in c(money, "factor", "tot_integ")) {
  if (any(!is.finite(d[[v]]))) stop(paste("Valor no finito en", v))
}
if (any(d$factor <= 0) || any(d$tot_integ < 1)) stop("Factor o tamano invalido")
for (g in groups) if (!all(d[[g]] %in% c(0, 1))) stop(paste("Bandera invalida", g))

# Estratos con una sola UPM: se informa y se usa el ajuste conservador.
psu_per_stratum <- tapply(d$upm, d$est_dis, function(x) length(unique(x)))
n_lonely <- sum(psu_per_stratum < 2)
options(survey.lonely.psu="adjust")
design <- survey::svydesign(ids=~upm, strata=~est_dis, weights=~factor,
                            nest=TRUE, data=d)
df_total <- survey::degf(design)
tcrit <- stats::qt(0.975, df=df_total)

rows <- list()
add <- function(...) rows[[length(rows) + 1L]] <<- data.frame(..., stringsAsFactors=FALSE)

# 1) Controles nacionales contra cifras publicadas (INEGI ENIGH 2024 NS).
tot_hog <- survey::svytotal(~factor_uno, update(design, factor_uno=1))
add(bloque="control_nacional", grupo="total_hogares", valor_grupo=NA,
    variable="hogares", medida="total", estimacion=as.numeric(coef(tot_hog)),
    error_estandar=as.numeric(survey::SE(tot_hog)), lim_inf_95=NA, lim_sup_95=NA,
    referencia_publicada=38.83e6)
for (nm in c("ingreso_corriente", "gasto_monetario")) {
  m <- survey::svymean(stats::as.formula(paste0("~", money[[nm]])), design)
  add(bloque="control_nacional", grupo="total_hogares", valor_grupo=NA,
      variable=nm, medida="media_trimestral", estimacion=as.numeric(coef(m)),
      error_estandar=as.numeric(survey::SE(m)),
      lim_inf_95=as.numeric(coef(m)) - tcrit * as.numeric(survey::SE(m)),
      lim_sup_95=as.numeric(coef(m)) + tcrit * as.numeric(survey::SE(m)),
      referencia_publicada=if (nm == "ingreso_corriente") 77864 else 47674)
}

# 2) Por grupo de dificultad funcional grave: medias, medianas y contrastes.
for (gname in names(groups)) {
  gvar <- groups[[gname]]
  fml_by <- stats::as.formula(paste0("~", gvar))
  for (nm in names(money)) {
    fml <- stats::as.formula(paste0("~", money[[nm]]))
    b <- survey::svyby(fml, fml_by, design, survey::svymean, covmat=TRUE)
    est <- coef(b); se <- survey::SE(b)
    for (k in c("0", "1")) {
      add(bloque="grupo", grupo=gname, valor_grupo=as.integer(k), variable=nm,
          medida="media_trimestral", estimacion=as.numeric(est[k]),
          error_estandar=as.numeric(se[names(est) == k]),
          lim_inf_95=as.numeric(est[k]) - tcrit * as.numeric(se[names(est) == k]),
          lim_sup_95=as.numeric(est[k]) + tcrit * as.numeric(se[names(est) == k]),
          referencia_publicada=NA)
    }
    dif <- survey::svycontrast(b, c(`1`=1, `0`=-1))
    rat <- survey::svycontrast(b, quote(`1` / `0`))
    de <- as.numeric(coef(dif)); ds <- as.numeric(survey::SE(dif))
    add(bloque="contraste", grupo=gname, valor_grupo=NA, variable=nm,
        medida="diferencia_media_con_menos_sin", estimacion=de, error_estandar=ds,
        lim_inf_95=de - tcrit * ds, lim_sup_95=de + tcrit * ds, referencia_publicada=NA)
    re <- as.numeric(coef(rat)); rs <- as.numeric(survey::SE(rat))
    add(bloque="contraste", grupo=gname, valor_grupo=NA, variable=nm,
        medida="razon_media_con_sobre_sin", estimacion=re, error_estandar=rs,
        lim_inf_95=re - tcrit * rs, lim_sup_95=re + tcrit * rs, referencia_publicada=NA)
    # Medianas con IC (metodo de Woodruff); sin contraste formal de medianas.
    q <- survey::svyby(fml, fml_by, design, survey::svyquantile, quantiles=0.5,
                       ci=TRUE, keep.var=TRUE)
    qci <- stats::confint(q)
    for (k in c("0", "1")) {
      add(bloque="grupo", grupo=gname, valor_grupo=as.integer(k), variable=nm,
          medida="mediana_trimestral", estimacion=as.numeric(coef(q)[k]),
          error_estandar=as.numeric(survey::SE(q)[names(coef(q)) == k]),
          lim_inf_95=as.numeric(qci[k, 1]), lim_sup_95=as.numeric(qci[k, 2]),
          referencia_publicada=NA)
    }
  }
  # Ingreso corriente por integrante (razon de totales): controla el tamano del hogar.
  r <- survey::svyby(~ing_cor, fml_by, design, survey::svyratio,
                     denominator=~tot_integ, covmat=TRUE)
  for (k in c("0", "1")) {
    e <- as.numeric(coef(r)[k]); s <- as.numeric(survey::SE(r)[names(coef(r)) == k])
    add(bloque="grupo", grupo=gname, valor_grupo=as.integer(k),
        variable="ingreso_corriente_por_integrante", medida="razon_trimestral",
        estimacion=e, error_estandar=s, lim_inf_95=e - tcrit * s,
        lim_sup_95=e + tcrit * s, referencia_publicada=NA)
  }
  dr <- survey::svycontrast(r, c(`1`=1, `0`=-1))
  e <- as.numeric(coef(dr)); s <- as.numeric(survey::SE(dr))
  add(bloque="contraste", grupo=gname, valor_grupo=NA,
      variable="ingreso_corriente_por_integrante", medida="diferencia_razon_con_menos_sin",
      estimacion=e, error_estandar=s, lim_inf_95=e - tcrit * s,
      lim_sup_95=e + tcrit * s, referencia_publicada=NA)
}

res <- do.call(rbind, rows)
res$cv <- ifelse(res$estimacion != 0, res$error_estandar / abs(res$estimacion), NA)
res$equivalente_mensual <- ifelse(grepl("trimestral", res$medida) |
                                    grepl("^diferencia", res$medida),
                                  res$estimacion / 3, NA)
is_contrast <- res$bloque == "contraste" & grepl("^diferencia", res$medida)
res$p_valor <- NA
res$p_valor[is_contrast] <- 2 * stats::pt(-abs(res$estimacion[is_contrast] /
                                                res$error_estandar[is_contrast]), df=df_total)
res$p_valor_holm <- NA
res$p_valor_holm[is_contrast] <- stats::p.adjust(res$p_valor[is_contrast], method="holm")
res$grados_libertad <- df_total
res$estratos_una_upm <- n_lonely
res$periodo_montos <- "trimestral, pesos por hogar"
res$calculo <- "R_survey_Taylor_ids_upm_strata_est_dis_weights_factor"

ctrl <- res[res$bloque == "control_nacional", ]
gap <- abs(ctrl$estimacion - ctrl$referencia_publicada) / ctrl$referencia_publicada
print(data.frame(variable=ctrl$variable, estimacion=round(ctrl$estimacion, 1),
                 publicado=ctrl$referencia_publicada, brecha_relativa=signif(gap, 3)))
if (check_official && any(gap > 0.005)) {
  stop("Los controles nacionales difieren > 0.5% de lo publicado: revisar insumo antes de usar.")
}
dir.create(dirname(out), recursive=TRUE, showWarnings=FALSE)
utils::write.csv(res, out, row.names=FALSE, fileEncoding="UTF-8")
cat("ESTIMACION ENIGH COMPLETADA:", nrow(res), "filas; gl =", df_total,
    "; estratos con una UPM =", n_lonely, "\nREPORTE:", out, "\n")
cat("ESTADO: estimaciones propias con diseno; montos TRIMESTRALES por hogar.\n")
